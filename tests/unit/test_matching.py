import pytest

from cadran.matching.matcher import CatalogMatcher, MatchResult, explain
from cadran.models import ItemKind, MatchMethod, MatchStatus
from cadran.normalization.classify import classify
from cadran.normalization.reference import reference_key

OMEGA = "omega-31030425001001"


def match(matcher: CatalogMatcher, title: str, **hints: str) -> MatchResult:
    evidence = matcher.read(title, **hints)
    kind = classify(title, has_reference=bool(evidence.found), brands=matcher.brands).kind
    return matcher.decide(title, kind, evidence)


@pytest.mark.parametrize(
    ("brand", "spelling", "key"),
    [
        ("Omega", "310.30.42.50.01.001", "31030425001001"),
        ("Omega", "310 30 42 50 01 001", "31030425001001"),
        ("Tissot", "t137.407.11.041.00", "T1374071104100"),
        ("Rolex", "M126610LN-0001", "126610LN"),
        ("Rolex", "126610 LN", "126610LN"),
        ("Tudor", "m7941a1a0ru-0001", "7941A1A0RU"),
        ("Seiko", "SRPD55K1", "SRPD55"),
        ("Seiko", "SPB143J1", "SPB143"),
        ("Seiko", "SRPB41", "SRPB41"),
    ],
)
def test_reference_keys(brand: str, spelling: str, key: str) -> None:
    assert reference_key(brand, spelling) == key


@pytest.mark.parametrize(
    ("title", "watch_id", "method"),
    [
        ("Omega Speedmaster Professional Moonwatch 310.30.42.50.01.001", OMEGA, MatchMethod.EXACT_REFERENCE),
        ("Montre Omega 31030425001001", OMEGA, MatchMethod.NORMALIZED_REFERENCE),
        ("Montre Omega 310 30 42 50 01 001", OMEGA, MatchMethod.NORMALIZED_REFERENCE),
        ("Rolex Submariner 126610 LV 41mm", "rolex-126610lv", MatchMethod.EXACT_REFERENCE),
        ("ROLEX M126610LN-0001 neuve", "rolex-126610ln", MatchMethod.EXACT_REFERENCE),
        ("Seiko SRPD55K1 automatic", "seiko-srpd55", MatchMethod.NORMALIZED_REFERENCE),
        ("Tissot T137 407 11 041 00 montre homme", "tissot-t1374071104100", MatchMethod.NORMALIZED_REFERENCE),
    ],
)
def test_reliable_matches(matcher: CatalogMatcher, title: str, watch_id: str, method: MatchMethod) -> None:
    result = match(matcher, title)
    assert (result.status, result.watch_id, result.method) == (MatchStatus.MATCHED, watch_id, method)
    assert result.confidence >= 0.95


@pytest.mark.parametrize(
    "title",
    [
        "Bracelet acier pour Omega Speedmaster 310.30.42.50.01.001",
        "Boîte vide Rolex Submariner 126610LN",
        "Cadran Rolex Submariner 126610LN",
        "Tudor Black Bay 58 79030N for repair",
        "Omega Speedmaster 310.30.42.50.01.001 watch strap",
    ],
)
def test_a_part_quoting_a_full_reference_is_never_matched(matcher: CatalogMatcher, title: str) -> None:
    result = match(matcher, title)
    assert result.status is MatchStatus.EXCLUDED
    assert result.watch_id is None
    assert result.confidence == 0
    assert len(result.candidates) == 1  # the mention stays traceable


@pytest.mark.parametrize(
    ("title", "reason"),
    [
        ("Rolex Submariner 126610 2022 box papers", "incomplete_reference"),
        ("Rolex 124060 / 126610LN watch", "several_references"),
        ("Seiko automatic watch 124060", "brand_conflict"),
        ("124060 neuve", "brand_not_confirmed"),
        ("Montre 671006 neuve", "brand_not_confirmed"),
        ("Rolex ou Tudor montre 124060", "several_brands"),
        ("Rolex Submariner montre 124060 ou 116610LN", "second_reference_not_in_catalog"),
        ("Tudor Black Bay 58 39mm montre", "several_models"),
    ],
)
def test_contradictory_evidence_stays_ambiguous(matcher: CatalogMatcher, title: str, reason: str) -> None:
    result = match(matcher, title)
    assert (result.status, result.reason, result.watch_id) == (MatchStatus.AMBIGUOUS, reason, None)


@pytest.mark.parametrize(
    "title",
    [
        "Tudor Black Bay 58 79030B 2020",  # close to 79030N, but another watch
        "Rolex Submariner 16610LN 1999",  # must not match 126610LN
        "Omega Speedmaster 311.30.42.30.01.005 montre",
        "Montre LIP Churchill C18 671947",  # the model name is known, the reference is not
        "Montre Orient Mako III Kamasu RA-AA0001B",
        "Laco Augsburg 42 861688.9 montre",
        "Hamilton Khaki Field Mechanical 38 mm H69999999",
    ],
)
def test_a_reference_outside_the_catalogue_is_not_replaced_by_a_neighbour(matcher: CatalogMatcher, title: str) -> None:
    result = match(matcher, title)
    assert (result.status, result.reason) == (MatchStatus.UNMATCHED, "reference_not_in_catalog")


def test_model_words_alone_are_only_probable(matcher: CatalogMatcher) -> None:
    result = match(matcher, "Montre Rolex Explorer II 42 mm")
    assert (result.status, result.watch_id) == (MatchStatus.PROBABLE, "rolex-226570")
    assert result.confidence < 0.95


def test_structured_hints_are_used(matcher: CatalogMatcher) -> None:
    result = match(matcher, "Submariner, belle montre", brand_hint="Rolex", reference_hint="124060")
    assert (result.status, result.watch_id) == (MatchStatus.MATCHED, "rolex-124060")


def test_every_catalogue_reference_matches_itself(matcher: CatalogMatcher, catalog) -> None:
    for watch in catalog.watches:
        for spelling in (watch.reference_number, watch.as_published.reference):
            assert match(matcher, f"Montre {watch.brand} {spelling}").watch_id == watch.watch_id


def test_a_slash_may_belong_to_a_reference_or_separate_two(matcher: CatalogMatcher) -> None:
    """Festina writes "F20344/2"; sellers write "SRPD55/SRPE93"."""
    evidence = matcher.read("Seiko SRPD55/SRPE93")
    assert set(evidence.found) == {"seiko-srpd55", "seiko-srpe93"}
    assert match(matcher, "Montre Seiko SRPD55/SRPE93").reason == "several_references"


@pytest.mark.parametrize("title", ["Montre Tudor Black Bay 54", "Montre Tudor Black Bay Chronographe bronze"])
def test_a_neighbouring_model_is_not_a_candidate(matcher: CatalogMatcher, title: str) -> None:
    result = match(matcher, title)
    assert (result.status, result.watch_id) == (MatchStatus.UNMATCHED, None)
    assert result.reason == "model_variant_not_in_catalog"


def test_every_decision_is_explained(matcher: CatalogMatcher) -> None:
    title = "Montre Omega Speedmaster 31030425001001"
    evidence = matcher.read(title)
    result = matcher.decide(title, ItemKind.WATCH, evidence)
    assert explain(result, evidence, ItemKind.WATCH, "watch_wording") == (
        "nature : watch (règle watch_wording)",
        "marque lue : Omega",
        f"référence lue : « 31030425001001 » pour {OMEGA}",
        "conclusion : matched, référence identique après normalisation",
    )
