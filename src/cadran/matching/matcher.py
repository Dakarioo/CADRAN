"""Deterministic matching of a listing with a catalogue reference.

Order of evidence: the reference as published, the reference after normalisation, an incomplete
reference, then brand and model words. Only the first two give a ``MATCHED`` status. Confidence
values are ordinal heuristics that rank the evidence; they are not probabilities.
"""

import re
from collections import defaultdict
from collections.abc import Iterable

from pydantic import BaseModel, ConfigDict

from cadran.catalog.brands import spellings
from cadran.catalog.models import Watch
from cadran.models import ItemKind, MatchMethod, MatchStatus
from cadran.normalization.reference import compact, reference_key
from cadran.normalization.text import clean, words

CONFIDENCE = {
    MatchMethod.EXACT_REFERENCE: 1.0,
    MatchMethod.NORMALIZED_REFERENCE: 0.95,
    MatchMethod.TITLE_FEATURES: 0.6,
    MatchMethod.PARTIAL_REFERENCE: 0.5,
    MatchMethod.NONE: 0.0,
}
AMBIGUOUS_CONFIDENCE = 0.3
MATCHER_VERSION = "4"
"""Stored with each result, so that an old decision is never compared with a new rule unknowingly."""

_TOKEN = re.compile(r"[A-Z0-9]+(?:[.\-/][A-Z0-9]+)*")
# References whose groups may be separated by spaces: "310 30 42 50 01 001", "T137 407 11 041 00".
_SPACED = re.compile(
    r"(?<![A-Z0-9])(?:\d{3}(?:[ .\-]?\d{2}){4}[ .\-]?\d{3}"
    r"|[CT] ?\d{3}[ .\-]?\d{3}[ .\-]?\d{2}[ .\-]?\d{3}[ .\-]?\d{2})(?![A-Z0-9])"
)
# Digits and letters typed apart: "126610 LN".
_SPLIT_SUFFIX = re.compile(r"(?<![A-Z0-9.\-])(M?\d{5,6})[ \-]([A-Z]{1,4})(?![A-Z0-9])")
# What a reference looks like, used to notice references that the catalogue does not hold.
_LOOKS_LIKE_REFERENCE = {
    "Rolex": re.compile(r"^M?\d{4,6}[A-Z]{0,5}(?:-\d{4})?$"),
    "Tudor": re.compile(r"^M?\d{4,5}[0-9A-Z]{0,6}(?:-\d{4})?$"),
    "Omega": re.compile(r"^\d{3}\.?(?:\d{2}\.?){4}\d{3}$|^\d{4}\.\d{2}(?:\.\d{2})?$"),
    "Seiko": re.compile(r"^[A-Z]{3}[A-Z0-9]\d{2}(?:[A-Z]\d)?$"),
    "Tissot": re.compile(r"^T\d{3}\.?\d{3}\.?\d{2}\.?\d{3}\.?\d{2}$"),
    "Certina": re.compile(r"^C\d{3}\.?\d{3}\.?\d{2}\.?\d{3}\.?\d{2}$"),
    "Citizen": re.compile(r"^[A-Z]{2}\d{4}-?\d{2}[A-Z]{1,2}$"),
    "Casio": re.compile(r"^[A-Z]{1,4}(?:-[A-Z]{0,2})?\d{2,5}[A-Z]{0,6}-\d[0-9A-Z]{0,7}$"),
    "Timex": re.compile(r"^T(?:W\d[A-Z]\d{5}|\d[A-Z]\d{3})[0-9A-Z]{0,2}$"),
    "Hamilton": re.compile(r"^H\d{8}$"),
    "Laco": re.compile(r"^86\d{4}(?:\.[0-9A-Z]{1,2}){0,3}$"),
    "LIP": re.compile(r"^67\d{4}$"),
    "Orient": re.compile(r"^R[AEF]-[A-Z]{2}[0-9A-Z]{4,5}[A-Z]$"),
}


def looks_like_reference(brand: str, text: str) -> bool | None:
    """Whether a text has the shape of a reference of this brand, ``None`` when the shape is not known."""
    shape = _LOOKS_LIKE_REFERENCE.get(brand)
    return None if shape is None else bool(shape.match(text.upper()))


_YEAR = re.compile(r"^(?:19|20)\d{2}$")
# Brands of their own, although their name holds the one of another manufacturer.
_SISTER_BRANDS = re.compile(r"(?<= )(?:grand|king) seiko(?= )")
# These references are short numbers: alone, they could be anything.
_NEEDS_BRAND = frozenset({"Rolex", "Tudor", "Laco", "LIP"})
_DIAMETER = re.compile(r"(?<![\d.,])(\d{2}(?:[.,]\d{1,2})?) ?mm\b", re.IGNORECASE)
# Words that separate neighbouring models: a "Black Bay 54" is not a "Black Bay". When the title
# holds one that the catalogue model does not have, that model is not a candidate.
_MODEL_QUALIFIERS = re.compile(
    r"\b(31|34|36|37|38|39|40|41|42|43|54|57|58|68|ii|gmt|pro|chrono|chronograph|chronographe|date|ceramic|bronze|gold"
    r"|fxd|lhd|p01|deepsea|ghost|reduced|racing|snoopy|ultra|skeleton|heart|moonphase|kinetic|solar|tuna|sumo|monster"
    r"|arnie|titanium|quartz|powermatic|digital)\b"
)
_SYNONYMS = {"chronograph": "chrono", "chronographe": "chrono"}

_REASONS = {
    "item_kind_uncertain": "la nature de l'objet reste incertaine",
    "several_references": "plusieurs références du catalogue sont citées",
    "incomplete_reference": "la référence est incomplète et désigne plusieurs montres",
    "reference_not_in_catalog": "la référence lue n'est pas au catalogue",
    "brand_conflict": "la marque lue contredit la référence",
    "several_brands": "plusieurs marques sont citées",
    "brand_not_confirmed": "référence courte sans marque pour la confirmer",
    "second_reference_not_in_catalog": "une seconde référence, absente du catalogue, est citée",
    "no_reference_and_no_single_brand": "ni référence, ni marque unique reconnue",
    "no_model_recognised": "marque reconnue, modèle non reconnu",
    "model_variant_not_in_catalog": "variante d'un modèle du catalogue, elle-même absente du catalogue",
    "several_models": "le nom correspond à plusieurs références",
    "brand_and_model_without_reference": "marque et modèle reconnus, référence absente",
    "exact_reference": "référence identique à celle du fabricant",
    "normalized_reference": "référence identique après normalisation",
}


class MatchResult(BaseModel):
    model_config = ConfigDict(frozen=True)

    status: MatchStatus
    method: MatchMethod = MatchMethod.NONE
    confidence: float = 0.0
    watch_id: str | None = None
    candidates: tuple[str, ...] = ()
    reason: str

    @property
    def is_reliable(self) -> bool:
        return self.status is MatchStatus.MATCHED


class ReferenceEvidence(BaseModel):
    """References read in a listing, before deciding what they mean."""

    model_config = ConfigDict(frozen=True)

    found: dict[str, MatchMethod] = {}
    partial: tuple[str, ...] = ()
    unknown: tuple[str, ...] = ()
    brands: tuple[str, ...] = ()
    spelled: dict[str, str] = {}
    """How each reference found was written in the listing."""


# "Automatique 60 heures" describes a hundred watches: a title made of such words names none of them.
_GENERIC = frozenset(
    {"acier", "automatic", "automatique", "bicolore", "bracelet", "chrono", "chronograph", "chronographe"}
    | {"classique", "cuir", "dore", "doree", "drive", "eco", "femme", "h", "heures", "homme", "j", "mm", "or"}
    | {"quartz", "racing", "rose", "solaire", "solar"}
)


class CatalogMatcher:
    def __init__(self, watches: Iterable[Watch]) -> None:
        self._watches = {watch.watch_id: watch for watch in watches}
        self.brands = tuple(dict.fromkeys(watch.brand for watch in self._watches.values()))
        self._names = {brand: spellings(brand) for brand in self.brands}
        self._by_key: dict[tuple[str, str], str] = {}
        self._by_digits: dict[str, list[str]] = defaultdict(list)
        self._models: dict[str, list[tuple[frozenset[str], set[str], Watch]]] = defaultdict(list)
        for watch in self._watches.values():
            model_words = frozenset(words(watch.model).split())
            if any(word not in _GENERIC and not word.isdigit() for word in model_words):
                self._models[watch.brand].append((model_words, self._qualifiers(watch.model), watch))
            self._by_key[watch.brand, watch.reference_key] = watch.watch_id
            root = re.match(r"^(\d{5,6})[A-Z]", watch.reference_key)
            if root:
                self._by_digits[root[1]].append(watch.watch_id)

    def knows(self, watch_id: str) -> bool:
        return watch_id in self._watches

    def watch(self, watch_id: str) -> Watch:
        return self._watches[watch_id]

    def read(
        self, title: str, *, brand_hint: str | None = None, reference_hint: str | None = None
    ) -> ReferenceEvidence:
        upper = clean(title).upper()
        if reference_hint:
            upper = f"{clean(reference_hint).upper()} | {upper}"
        folded = _SISTER_BRANDS.sub(" ", f" {words(title)} {words(brand_hint or '')} ")
        brands = tuple(brand for brand, names in self._names.items() if any(f" {name} " in folded for name in names))

        found: dict[str, MatchMethod] = {}
        spelled: dict[str, str] = {}
        partial: list[str] = []
        unknown: list[str] = []
        joined = {f"{digits}{letters}" for digits, letters in _SPLIT_SUFFIX.findall(upper)}
        spaced = {re.sub(r"\s", "", text) for text in _SPACED.findall(upper)}
        tokens = _TOKEN.findall(upper)
        # A slash belongs to some references ("F20344/2") and separates others ("SPB143/SPB145").
        parts = [part for token in tokens if "/" in token and not self._lookup(token) for part in token.split("/")]
        for token in [*tokens, *parts, *sorted(joined), *sorted(spaced)]:
            matches = self._lookup(token)
            if matches:
                for watch_id, method in matches.items():
                    if found.get(watch_id) is not MatchMethod.EXACT_REFERENCE:
                        found[watch_id] = method
                        spelled[watch_id] = token
            elif token not in joined:
                partial.extend(self._by_digits.get(token.removeprefix("M"), []))
                if self._looks_unknown(token, brands):
                    unknown.append(token)
        # "126610 LN" reads as the root 126610 and as the full reference: keep the latter.
        roots = {compact(self._watches[watch_id].reference_number) for watch_id in found}
        partial = [watch_id for watch_id in partial if not found]
        unknown = [token for token in unknown if not any(root.startswith(compact(token)) for root in roots)]
        return ReferenceEvidence(
            found=found,
            partial=tuple(dict.fromkeys(partial)),
            unknown=tuple(unknown),
            brands=brands,
            spelled=spelled,
        )

    def decide(self, title: str, kind: ItemKind, evidence: ReferenceEvidence) -> MatchResult:
        mentioned = tuple(evidence.found) or evidence.partial
        if kind is ItemKind.AMBIGUOUS:
            return MatchResult(status=MatchStatus.AMBIGUOUS, candidates=mentioned, reason="item_kind_uncertain")
        if kind is not ItemKind.WATCH:
            return MatchResult(status=MatchStatus.EXCLUDED, candidates=mentioned, reason=f"item_is_{kind.value}")

        if len(evidence.found) > 1:
            return self._ambiguous(tuple(evidence.found), "several_references")
        if evidence.found:
            return self._single_reference(evidence)
        if evidence.partial:
            return MatchResult(
                status=MatchStatus.AMBIGUOUS,
                method=MatchMethod.PARTIAL_REFERENCE,
                confidence=CONFIDENCE[MatchMethod.PARTIAL_REFERENCE],
                candidates=evidence.partial,
                reason="incomplete_reference",
            )
        if evidence.unknown:
            return MatchResult(status=MatchStatus.UNMATCHED, reason="reference_not_in_catalog")
        return self._title_features(title, evidence.brands)

    def _lookup(self, token: str) -> dict[str, MatchMethod]:
        matches = {}
        for brand in self.brands:
            watch_id = self._by_key.get((brand, reference_key(brand, token)))
            if watch_id is None:
                continue
            watch = self._watches[watch_id]
            published = {watch.reference_number.upper(), watch.as_published.reference.upper()}
            matches[watch_id] = MatchMethod.EXACT_REFERENCE if token in published else MatchMethod.NORMALIZED_REFERENCE
        return matches

    def _looks_unknown(self, token: str, brands: tuple[str, ...]) -> bool:
        if _YEAR.match(token):
            return False
        return any(brand in _LOOKS_LIKE_REFERENCE and _LOOKS_LIKE_REFERENCE[brand].match(token) for brand in brands)

    def _single_reference(self, evidence: ReferenceEvidence) -> MatchResult:
        ((watch_id, method),) = evidence.found.items()
        brand = self._watches[watch_id].brand
        if evidence.brands and brand not in evidence.brands:
            return self._ambiguous((watch_id,), "brand_conflict")
        if len(evidence.brands) > 1:
            return self._ambiguous((watch_id,), "several_brands")
        if brand in _NEEDS_BRAND and not evidence.brands:
            return self._ambiguous((watch_id,), "brand_not_confirmed")
        if evidence.unknown:
            return self._ambiguous((watch_id,), "second_reference_not_in_catalog")
        return MatchResult(
            status=MatchStatus.MATCHED,
            method=method,
            confidence=CONFIDENCE[method],
            watch_id=watch_id,
            candidates=(watch_id,),
            reason=method.value,
        )

    def _title_features(self, title: str, brands: tuple[str, ...]) -> MatchResult:
        if len(brands) != 1:
            return MatchResult(status=MatchStatus.UNMATCHED, reason="no_reference_and_no_single_brand")
        folded = set(words(title).split())
        qualifiers = self._qualifiers(title)
        named = [entry for entry in self._models[brands[0]] if entry[0] <= folded]
        compatible = [(len(model_words), watch) for model_words, own, watch in named if qualifiers <= own]
        if named and not compatible:
            return MatchResult(
                status=MatchStatus.UNMATCHED,
                candidates=tuple(watch.watch_id for _, _, watch in named),
                reason="model_variant_not_in_catalog",
            )
        best = max((size for size, _ in compatible), default=0)
        candidates = [watch for size, watch in compatible if size == best]
        diameter = _DIAMETER.search(title)
        if diameter:
            stated = float(diameter[1].replace(",", "."))
            candidates = [
                w for w in candidates if w.case_diameter_mm is None or abs(w.case_diameter_mm - stated) <= 0.5
            ]
        identifiers = tuple(watch.watch_id for watch in candidates)
        if not identifiers:
            return MatchResult(status=MatchStatus.UNMATCHED, reason="no_model_recognised")
        if len(identifiers) > 1:
            return self._ambiguous(identifiers, "several_models", MatchMethod.TITLE_FEATURES)
        return MatchResult(
            status=MatchStatus.PROBABLE,
            method=MatchMethod.TITLE_FEATURES,
            confidence=CONFIDENCE[MatchMethod.TITLE_FEATURES],
            watch_id=identifiers[0],
            candidates=identifiers,
            reason="brand_and_model_without_reference",
        )

    @staticmethod
    def _qualifiers(text: str) -> set[str]:
        """Distinguishing words of a model name. A diameter in millimetres is not one of them."""
        found = _MODEL_QUALIFIERS.findall(words(_DIAMETER.sub(" ", text)))
        return {_SYNONYMS.get(word, word) for word in found}

    @staticmethod
    def _ambiguous(candidates: tuple[str, ...], reason: str, method: MatchMethod = MatchMethod.NONE) -> MatchResult:
        return MatchResult(
            status=MatchStatus.AMBIGUOUS,
            method=method,
            confidence=AMBIGUOUS_CONFIDENCE,
            candidates=candidates,
            reason=reason,
        )


def explain(result: MatchResult, evidence: ReferenceEvidence, kind: ItemKind, kind_rule: str) -> tuple[str, ...]:
    """The decision in plain words, from what was read to the conclusion."""
    steps = [f"nature : {kind.value} (règle {kind_rule})"]
    if evidence.brands:
        steps.append(f"marque lue : {', '.join(evidence.brands)}")
    if evidence.found:
        read = (f"« {evidence.spelled.get(watch_id, '?')} » pour {watch_id}" for watch_id in evidence.found)
        steps.append(f"référence lue : {', '.join(read)}")
    if evidence.partial:
        steps.append(f"racine de référence partagée par : {', '.join(evidence.partial)}")
    if evidence.unknown:
        steps.append(f"référence hors catalogue : {', '.join(evidence.unknown)}")
    reason = _REASONS.get(result.reason, f"objet écarté : {result.reason}")
    steps.append(f"conclusion : {result.status.value}, {reason}")
    return tuple(steps)
