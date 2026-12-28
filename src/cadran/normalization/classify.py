"""Rule-based identification of what a listing really sells.

A dial for a Submariner quotes the full reference of the Submariner. Keeping such a listing would
corrupt every price statistic, so the rules favour caution: contradictory or insufficient evidence
gives ``AMBIGUOUS``, which is excluded from reliable data.

Rules run from the most explicit wording to the weakest hint. Vocabulary: French and English, plus the
most common German, Dutch, Spanish and Italian terms.
"""

import re
from typing import NamedTuple

from cadran.models import ItemKind
from cadran.normalization.text import words


class Classification(NamedTuple):
    kind: ItemKind
    rule: str


# Accessory nouns. Longer expressions come first so that "bezel insert" wins over "bezel".
_NOUNS: dict[ItemKind, str] = {
    ItemKind.STRAP: (
        "bracelets?|straps?|watch ?bands?|bands?|armband|lederband|kautschukband|nato|horlogeband(?:en|je)?"
        "|correas?|cinturin[oi]"
    ),
    ItemKind.CASE: "boitiers? nus?|boitiers?|watch ?cases?|cases?|gehause|carrures?|horlogekast(?:en)?",
    ItemKind.BOX: (
        "watch ?box(?:es)?|boites? a montres?|boites? de montres?|coffrets?|ecrins?|etuis?|box(?:es)?|uhrenbox"
        "|horlogedoos|doos(?:je)?|scatol[ae]"
    ),
    ItemKind.PART: (
        "bezel inserts?|inserts?|bezels?|lunettes?|cadrans?|dials?|zifferblatt|aiguilles?|hands?|handset|zeiger"
        "|couronnes?|crowns?|verres?|crystals?|glass|mouvements?|movements?|calibres?|calibers?|uhrwerk"
        "|maillons?|links?|boucles?|fermoirs?|clasps?|buckles?|deployants?|poussoirs?|pushers?"
        "|fonds? de boite|case ?backs?|joints?|gaskets?|rotors?|masse oscillante|balanciers?|tiges?|stems?"
        "|wijzerplaat|wijzers|uurwerk|esferas?|bisel(?:es)?|agujas|quadrant[ei]|ghier[ae]|lancette"
    ),
    ItemKind.OTHER: (
        "notices?|manuels?|manuals?|modes? d emploi|livrets?|booklets?|catalogues?|catalogs?|brochures?"
        "|publicites?|pubs?|advert(?:isement)?s?|posters?|affiches?|certificats?|certificates?|warranty cards?"
        "|porte cles|key ?rings?|key ?chains?|hang ?tags?|remontoirs?|watch ?winders?|outils?|tools?"
        "|handleiding|anleitung|manual de uso|libretto"
    ),
}
# "Pile neuve" describes a watch that works: a battery is for sale only when the title starts with it.
_BATTERY = "|piles?|batteries?|battery"
_KINDS = tuple(_NOUNS)
_ANY_NOUN = "|".join(_NOUNS.values())

_REPAIR = re.compile(
    r"\b(pour (?:reparation|pieces)|a reparer|en panne|hors service|ne fonctionne (?:pas|plus)|hs|not working"
    r"|non working|for (?:parts|repair|spares)|parts or repair|spares or repair|defekt|bastler"
    r"|defect|werkt niet|voor onderdelen|no funciona|averiado|para piezas|non funzionante|guasto|per ricambi"
    r"|(?:service|forfait) (?:de )?(?:reparation|revision|restauration|polissage)"
    r"|(?:repair|overhaul|polishing|restoration) service|reparation (?:de )?montres?|watch repair)\b"
)
_IMITATION = re.compile(
    r"\b(homage|hommage|replicas?|repliques?|copie|imitation|fake|aftermarket|custom|mod|modded|style rolex"
    r"|namaak|nachbau|imitacion|imitazione)\b"
)
_SPARES = re.compile(r"\b(pieces? detachees?|spare parts?|ersatzteile?|lot de pieces|parts lot)\b")
_EMPTY_BOX = re.compile(
    r"\b(empty box|box only|(?:boite|coffret|ecrin)s? (?:vides?|seule?s?)|leere box|nur box|leerbox"
    r"|box (?:and|et) papers? only|(?:boite|box) sans montre|sans (?:la )?montre|no watch|without watch"
    r"|watch not included|montre non (?:incluse|fournie)"
    r"|lege doos|zonder horloge|caja vacia|sin reloj|scatola vuota|senza orologio)\b"
)
# "with box and papers", "avec boite et papiers", "on bracelet": accessories sold with the watch.
_INCLUDED = re.compile(
    r"\b(?:with|w|avec|mit|on|sur|full set|incl|including|and|et|und|plus)(?: (?:original|its|son|sa|the|a|an|un"
    rf"|une|new|extra|steel|acier|leather|cuir|rubber|jubilee|oyster|2))* (?:{_ANY_NOUN})\b"
    r"|\b(?:full set|box (?:and|et|n) papers?|boites? (?:et|\+)? ?papiers?|box papers?|b p)\b"
    r"|\b(?:doos en papieren|(?:met|con) (?:originele |originale? )?(?:doos|caja|scatola|correa|cinturino|horlogeband)"
    r"|caja y papeles|scatola e (?:documenti|garanzia))\b"
)
_ADJECTIVES = (
    "black|white|blue|green|red|silver|grey|gray|brown|champagne|ceramic|steel|gold|sunburst|yellow|pink|cream"
    "|polished|brushed|satin|fluted|riveted|rivet|date|automatic|quartz|mechanical|manual|swiss|leather|rubber|jubilee|oyster|sapphire|rotating"
    "|zwarte?|blauwe?|groene?|witte?|zilveren|stalen|leren|rubberen|schwarze[ns]?|blaue[ns]?|grune[ns]?|weisse[ns]?"
)
_FRENCH_ADJECTIVES = (
    "noire?|blanche?|blanc|bleue?|verte?|rouge|argent|argente|grise?|brune?|marron|champagne|ceramique|acier|or"
    "|dore|automatique|mecanique|quartz|manuel|suisse|cuir|caoutchouc|saphir|jubile|oyster|tournante|cannelee?|jaune|rose"
    "|negr[ao]|azul|verde|blanc[ao]|plata|acero|piel|cuero|ner[ao]|blu|bianc[ao]|acciaio|pelle|gomma"
)
# "black dial", "cadran noir": describes the watch.
_DESCRIPTIVE = re.compile(
    rf"\b(?:{_ADJECTIVES}) (?:{_ANY_NOUN})\b|\b(?:{_ANY_NOUN}) (?:en |in )?(?:{_FRENCH_ADJECTIVES})\b"
)
# Compounds that name an accessory wherever they stand: "Submariner 124060 watch box".
_COMPOUNDS: dict[ItemKind, str] = {
    ItemKind.STRAP: r"watch ?(?:straps?|bands?|bracelets?)|bracelets? de montres?|lederband|kautschukband",
    ItemKind.CASE: r"watch ?cases?",
    ItemKind.BOX: r"watch ?box(?:es)?|boites? (?:a|de) montres?|uhrenbox",
    ItemKind.PART: r"bezel inserts?|case ?backs?|fonds? de boite|watch ?(?:parts?|movements?|dials?|hands|crowns?)",
}
# Explicit wording: strong enough to outweigh an accessory noun left unexplained.
_STRONG_WATCH = re.compile(
    r"\b(montres?|watch|watches|wristwatch|armbanduhr|uhr|full set"
    r"|polshorloges?|herenhorloges?|dameshorloges?|reloj(?:es)?|orologi[o]?)\b"
)
# Attributes of a watch that parts also quote (year, size, winding): useful only without such a noun.
_WEAK_WATCH = re.compile(
    r"\b(chronographe?s?|chronograph|automatic|automatique|diver|plongee|men s|ladies|homme|femme|complete"
    r"|horloge|heren|dames|hombre|mujer"
    r"|uomo|donna|chronograaf|cronografo|automatico)\b"
    r"|\b\d{2}(?: \d)? ?mm\b|\b(?:19[3-9]\d|20[0-4]\d)\b"
)
_PEOPLE = (
    r"(?:hommes?|femmes?|dames?|lui|elle|men|women|him|her|ladies|herren|damen|heren"
    r"|hombre|mujer|uomo|donna|poignets?|wrists?)"
)
_INTENDED_FOR = "for|pour|fur|voor|para|per|fits?|compatible|passend|adaptable"
_LEADING_QUALIFIERS = (
    r"(?:(?:genuine|originale?|authentic|authentique|oem|new|neuf|neuve|nos|used|vintage|rare|lot de"
    r"|\d{1,2}) )*"
)


def leading_accessory(title: str) -> ItemKind | None:
    """Kind of a title that opens with the name of an accessory: "Batterie Citizen 295-5100"."""
    text = words(title)
    for kind in _KINDS:
        nouns = _NOUNS[kind] + (_BATTERY if kind is ItemKind.PART else "")
        if re.match(rf"(?:{nouns})\b", text):
            return kind
    return None


def classify(title: str, *, has_reference: bool = False, brands: tuple[str, ...] = ()) -> Classification:
    """Classify a title. ``has_reference`` tells that a catalogue reference was read in it."""
    text = words(title)
    if not text:
        return Classification(ItemKind.AMBIGUOUS, "empty_title")

    if _IMITATION.search(text):
        return Classification(ItemKind.AMBIGUOUS, "imitation_or_modified")
    if _REPAIR.search(text):
        return Classification(ItemKind.REPAIR, "repair_wording")
    if _EMPTY_BOX.search(text):
        return Classification(ItemKind.BOX, "empty_box_wording")
    if _SPARES.search(text):
        return Classification(ItemKind.PART, "spare_parts_wording")

    brand = "|".join(re.escape(words(name)) for name in brands)
    brand_prefix = rf"(?:(?:{brand}) )?" if brand else ""
    for kind in _KINDS:
        nouns = _NOUNS[kind]
        if re.search(rf"\b(?:{nouns}) (?:only|seule?s?|nur|uniquement)\b|\b(?:only|nur) (?:{nouns})\b", text):
            return Classification(kind, "accessory_only")
    for kind in _KINDS:
        nouns = _NOUNS[kind]
        # "Cadran pour ...", "bezel insert for ...", "strap fits ..."
        if re.search(
            rf"\b(?:{nouns})(?: \w+){{0,3}} (?:{_INTENDED_FOR})\b(?! {_PEOPLE}\b)",
            text,
        ) and not re.match(rf"{_LEADING_QUALIFIERS}(?:montre|watch)\b", text):
            return Classification(kind, "accessory_for_watch")
    for kind in _KINDS:
        # "Cadran Rolex 126610LN", "Rolex dial 126610LN", "Genuine Omega bracelet ...": head noun first.
        nouns = _NOUNS[kind] + (_BATTERY if kind is ItemKind.PART else "")
        head = rf"{_LEADING_QUALIFIERS}{brand_prefix}{_LEADING_QUALIFIERS}(?:{nouns})\b"
        if re.match(head, text):
            return Classification(kind, "leading_accessory_noun")

    remaining = _DESCRIPTIVE.sub(" ", _INCLUDED.sub(" ", text))
    for kind, compounds in _COMPOUNDS.items():
        if re.search(rf"\b(?:{compounds})\b", remaining):
            return Classification(kind, "accessory_compound")
    if _STRONG_WATCH.search(text):
        return Classification(ItemKind.WATCH, "watch_wording")
    if re.search(rf"\b(?:{_ANY_NOUN})\b", remaining):
        return Classification(ItemKind.AMBIGUOUS, "unexplained_accessory_noun")
    if _WEAK_WATCH.search(text):
        return Classification(ItemKind.WATCH, "watch_attributes")
    if has_reference:
        return Classification(ItemKind.WATCH, "reference_without_accessory")
    return Classification(ItemKind.AMBIGUOUS, "insufficient_evidence")


# "Montres-bracelets" are wristwatches: read before the accessory nouns.
_WATCH_CATEGORY = re.compile(
    r"\b(montres? bracelets?|wrist ?watches|wristwatch|armbanduhren|polshorloges|relojes de pulsera)\b"
)
_ACCESSORY_CATEGORY = re.compile(r"\b(pieces?|parts?|outils?|tools?|accessoires?|accessories|onderdelen|ersatzteile)\b")

_MIXED_CATEGORY = re.compile(r"\b(bijoux|bijouterie|jewell?ery|sieraden|schmuck|joyas|gioielli)\b")


def category_kind(category: str) -> ItemKind | None:
    """Kind announced by the category of the listing, or ``None`` when it says nothing useful."""
    text = words(category)
    if _WATCH_CATEGORY.search(text):
        return ItemKind.WATCH
    if _MIXED_CATEGORY.search(text):
        return None
    for kind, nouns in _NOUNS.items():
        # "Pièces, outils, accessoires" is a category of parts, although tools are something else.
        if kind is ItemKind.OTHER and _ACCESSORY_CATEGORY.search(text):
            return ItemKind.PART
        if re.search(rf"\b(?:{nouns})\b", text):
            return kind
    return ItemKind.WATCH if _STRONG_WATCH.search(text) else None


def with_category(from_title: Classification, announced: ItemKind | None) -> Classification:
    """Combine the title with what the source announces.

    The title wins when it is explicit: sellers put straps in the watch category every day. The
    category only settles an undecided title, and a contradiction stays ``AMBIGUOUS``.
    """
    if announced is None or announced is from_title.kind:
        return from_title
    if from_title.rule == "insufficient_evidence":
        return Classification(announced, "category")
    if from_title.kind is ItemKind.WATCH and announced is not ItemKind.AMBIGUOUS:
        return Classification(ItemKind.AMBIGUOUS, "category_contradicts_title")
    return from_title
