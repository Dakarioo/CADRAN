import pytest

from cadran.matching.matcher import CatalogMatcher
from cadran.models import ItemKind
from cadran.normalization.classify import classify
from cadran.normalization.text import fold, words

K = ItemKind


@pytest.mark.parametrize(
    ("title", "kind"),
    [
        # Complete watches, including those that quote their accessories.
        ("Omega Speedmaster Professional Moonwatch 310.30.42.50.01.001", K.WATCH),
        ("Rolex Submariner Date 126610LN 2021 Full Set", K.WATCH),
        ("Montre Omega Speedmaster 310.30.42.50.01.001 bracelet acier", K.WATCH),
        ("Rolex Datejust 41 126334 blue dial jubilee bracelet", K.WATCH),
        ("Rolex Datejust 41 126334 cadran bleu lunette cannelée bracelet jubilé 2022", K.WATCH),
        ("Tudor Pelagos 25600TN with box and papers", K.WATCH),
        ("Rolex Oyster Perpetual 36 126000 boîte et papiers 2023", K.WATCH),
        ("Tudor 79030N Uhr mit Box und Papieren", K.WATCH),
        ("Omega Seamaster 210.30.42.20.01.001 with extra strap", K.WATCH),
        ("Rolex Submariner 124060 bracelet pour homme montre 2021", K.WATCH),
        # Accessories and parts that quote a complete reference.
        ("Bracelet acier pour Omega Speedmaster 310.30.42.50.01.001", K.STRAP),
        ("Omega bracelet 310.30.42.50.01.001 steel 20mm", K.STRAP),
        ("Omega Speedmaster 310.30.42.50.01.001 watch strap", K.STRAP),
        ("Boîtier seul Seiko SRPD55", K.CASE),
        ("Rolex Submariner 124060 case only", K.CASE),
        ("Boîte vide Rolex Submariner 126610LN", K.BOX),
        ("Rolex Submariner 124060 watch box", K.BOX),
        ("Rolex Submariner 124060 sans montre écrin et papiers", K.BOX),
        ("Rolex box Submariner 126610LN 2021", K.BOX),
        ("Cadran Rolex Submariner 126610LN noir", K.PART),
        ("bezel insert for Rolex 126610LN ceramic", K.PART),
        ("Rolex Submariner 126610LN bezel insert 2021", K.PART),
        ("Omega Speedmaster montre 310.30.42.50.01.001 cadran seul", K.PART),
        ("Verre saphir montre Tissot PRX T137.407.11.041.00", K.PART),
        ("Aiguilles Seiko SRPD55", K.PART),
        ("Pièces détachées Seiko SRPD55", K.PART),
        ("Seiko 5 Sports SRPD55 for parts or repair", K.REPAIR),
        ("Rolex Submariner Date 126610LN en panne", K.REPAIR),
        ("Service de révision montre Omega", K.REPAIR),
        ("Notice Omega Speedmaster 310.30.42.50.01.001", K.OTHER),
        # Not enough evidence: excluded rather than guessed.
        ("Rolex Submariner 124060 hands", K.AMBIGUOUS),
        ("Rolex 126610LN dial and hands 2021 original", K.AMBIGUOUS),
        ("Rolex GMT-Master II 126710BLRO bracelet links", K.AMBIGUOUS),
        ("Seiko mod homage Submariner 124060", K.AMBIGUOUS),
        ("Omega", K.AMBIGUOUS),
        ("!!!", K.AMBIGUOUS),
    ],
)
def test_identifies_what_is_sold(title: str, kind: ItemKind, matcher: CatalogMatcher) -> None:
    has_reference = bool(matcher.read(title).found)
    assert classify(title, has_reference=has_reference, brands=matcher.brands).kind is kind


def test_case_and_accents_do_not_change_the_result(matcher: CatalogMatcher) -> None:
    for title in ("BOÎTE VIDE ROLEX", "boite vide rolex", "Boi\u0302te  vide Rolex"):
        assert classify(title, brands=matcher.brands).kind is ItemKind.BOX


def test_folding() -> None:
    assert fold("Étanchéité  Œuvre ß") == "etancheite oeuvre ss"
    assert words("310.30-42/Bleu") == "310 30 42 bleu"
