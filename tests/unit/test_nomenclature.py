"""Brands, references, product codes and conditions: one spelling, and nothing merged by resemblance."""

import pytest

from cadran.catalog.brands import brand_slug, canonical_brand, watch_identifier
from cadran.collectors.auction_results.collector import manufacturer_reference
from cadran.matching.matcher import CatalogMatcher, looks_like_reference
from cadran.models import ItemKind
from cadran.normalization.attributes import ConditionGrade, WatchCategory, condition_grade, watch_category
from cadran.normalization.gtin import valid_gtin
from cadran.normalization.reference import reference_key


@pytest.mark.parametrize(
    ("published", "expected"),
    [
        ("CASIO", "Casio"),
        ("G-Shock", "Casio"),
        ("  Citizen  Watch ", "Citizen"),
        ("François-Paul Journe", "F.P. Journe"),
        ("Grand Seiko", "Grand Seiko"),
        ("Certina", "Certina"),
        ("Une Marque  Inconnue", "Une Marque Inconnue"),
    ],
)
def test_brand_spellings(published: str, expected: str) -> None:
    assert canonical_brand(published) == expected


def test_identifiers_do_not_depend_on_the_spelling() -> None:
    assert brand_slug("A. Lange & Söhne") == "alangesohne"
    assert watch_identifier("G-Shock", "GA21001A1") == watch_identifier("Casio", "GA21001A1") == "casio-ga21001a1"


@pytest.mark.parametrize(
    ("brand", "first", "second", "is_same"),
    [
        ("Casio", "A158WEA-9EF", "A158WEA-9", True),
        ("Casio", "A168WG-9", "A168WG-9EF", True),
        ("Casio", "A168WEM-1", "A168WEM-2", False),
        ("Casio", "GA-2100-1A1ER", "GA-2100-1A1", True),
        ("Citizen", "BN0150-10E", "BN0150-28E", False),
        ("Seiko", "SRPD55K1", "SRPD55", True),
        ("Tissot", "T137.407.11.041.00", "T1374071104100", True),
        ("Tissot", "T137.407.11.041.00", "T137.407.11.051.00", False),
        ("Certina", "C032.207.11.056.00", "C0322071105600", True),
    ],
)
def test_two_spellings_or_two_watches(brand: str, first: str, second: str, is_same: bool) -> None:
    assert (reference_key(brand, first) == reference_key(brand, second)) is is_same


@pytest.mark.parametrize(
    ("brand", "text", "expected"),
    [
        ("Casio", "A158WEA-9EF", True),
        ("Citizen", "NJ0150-81E", True),
        ("Timex", "TW2V49700", True),
        ("Certina", "C032.207.11.056.00", True),
        ("Citizen", "Promaster", False),
        ("Festina", "F20344/2", None),
    ],
)
def test_the_shape_of_a_reference(brand: str, text: str, expected: bool | None) -> None:
    assert looks_like_reference(brand, text) is expected


def test_a_title_made_of_common_words_names_no_watch(matcher: CatalogMatcher) -> None:
    for title in ("Montre Citizen automatique 60 heures", "Citizen Eco-Drive femme acier", "Seiko chronographe quartz"):
        evidence = matcher.read(title)
        assert matcher.decide(title, ItemKind.WATCH, evidence).watch_id is None


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("4971850433613", "4971850433613"),
        (" 4971850433613 ", "4971850433613"),
        ("4971850433614", None),  # wrong check digit
        ("0000000000000", None),
        ("49718504", None),
        ("", None),
        (None, None),
    ],
)
def test_product_codes(code: str | None, expected: str | None) -> None:
    assert valid_gtin(code) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("Neuf", ConditionGrade.NEW),
        ("Comme neuf", ConditionGrade.VERY_GOOD),
        ("Neuf de stock ancien (NOS)", ConditionGrade.UNWORN),
        ("Très bon état", ConditionGrade.VERY_GOOD),
        ("Bon état", ConditionGrade.GOOD),
        ("Pour pièces, ne fonctionne pas", ConditionGrade.FOR_PARTS),
        ("Voir photos", None),
        (None, None),
    ],
)
def test_conditions(text: str | None, expected: ConditionGrade | None) -> None:
    assert condition_grade(text) is expected


def test_the_scale_of_a_supplier_comes_first() -> None:
    assert condition_grade("Neuf", {"neuf": ConditionGrade.UNWORN}) is ConditionGrade.UNWORN


def test_only_a_stated_category_counts() -> None:
    assert watch_category("diver") is WatchCategory.DIVER
    assert watch_category("montre de plongée") is None


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("126595 SARO", "126595 SARO"),
        ("AK-02", "AK-02"),
        ("6262, inside caseback stamped 6239", "6262"),
        ("No. 007", None),
        ("London Crash", None),
        ("", None),
    ],
)
def test_the_reference_of_an_auction_lot(text: str, expected: str | None) -> None:
    assert manufacturer_reference(text) == expected
