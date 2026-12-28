from datetime import timedelta

import pytest

from cadran.matching.matcher import CatalogMatcher
from cadran.models import PriceType, RawListing
from cadran.normalization.fx import RateTable
from cadran.pipelines.transform import normalize
from cadran.quality.checks import check_batch, check_listing, is_usable
from cadran.storage.repository import NormalizedListing, StoredBatch, StoredListing
from tests.conftest import NOW

STORED = StoredListing(listing_id=1, is_new=True, new_observation=True, previous_price=None, previous_currency=None)


def listing(matcher: CatalogMatcher, title: str, **fields: object) -> NormalizedListing:
    raw = RawListing(external_id="A", title=title, price_text="100 EUR", **fields)  # type: ignore[arg-type]
    return normalize(raw, matcher, RateTable([], max_age_days=5), NOW.date())


def rules(matcher: CatalogMatcher, title: str, **fields: object) -> list[str]:
    issues = check_listing(listing(matcher, title, **fields), STORED, source_code="s", now=NOW, price_jump_ratio=0.4)
    return [issue.rule for issue in issues]


def batch(count: int = 0, **fields: object) -> StoredBatch:
    defaults = {"listings": (STORED,) * count, "events": {}, "expected": 0, "shrunk": False}
    return StoredBatch(**{**defaults, **fields})  # type: ignore[arg-type]


def test_controls_of_a_listing(matcher: CatalogMatcher) -> None:
    title = "Montre Rolex 124060"
    assert rules(matcher, title) == []
    assert rules(matcher, title, listed_at=NOW + timedelta(minutes=30)) == []
    assert rules(matcher, title, listed_at=NOW + timedelta(hours=2)) == ["date_in_future"]
    assert rules(matcher, "Montre Rolex 124060 126610LN") == ["reference_inconsistent"]


def test_controls_of_a_batch(matcher: CatalogMatcher) -> None:
    def found(listings: list[NormalizedListing], stored: StoredBatch, **options: bool) -> list[str]:
        issues = check_batch(
            listings, stored, [], source_code="s", max_unmatched_ratio=0.5, max_batch_ratio=1.5, **options
        )
        return [issue.rule for issue in issues]

    unknown = listing(matcher, "Montre Rolex 16610")
    known = listing(matcher, "Montre Rolex 124060")
    assert found([known], batch(1)) == []
    assert found([], batch()) == ["no_record"]
    assert found([known], batch(1), truncated=True) == ["collection_truncated"]
    assert found([known], batch(1, expected=10, shrunk=True)) == ["collection_shrunk"]
    assert found([known], batch(1, expected=1)) == []
    assert found([known] * 4, batch(4, expected=2))[-1] == "collection_grew"
    assert found([unknown], batch(1)) == ["too_many_unmatched"]
    assert found([known, known], batch(2)) == ["possible_duplicate"] * 2


@pytest.mark.parametrize(
    ("price_type", "usable"),
    [
        (PriceType.ASKING, True),
        (PriceType.RETAIL_LIST, True),
        (PriceType.SOLD, True),
        (PriceType.CURRENT_BID, False),
        (PriceType.STARTING_PRICE, False),
    ],
)
def test_a_price_that_says_nothing_of_the_outcome_is_not_usable(
    matcher: CatalogMatcher, price_type: PriceType, usable: bool
) -> None:
    assert is_usable(listing(matcher, "Montre Rolex 124060", price_type=price_type)) is usable


def test_a_product_file_identifies_watches_outside_the_catalogue(matcher: CatalogMatcher) -> None:
    fields = {"brand_hint": "Testora", "reference_hint": "TA-100", "collection_hint": "Alpha"}
    trusted = listing(matcher, "Montre Testora", identity_from_source=True, **fields)
    assert trusted.identity is not None
    assert (trusted.identity.origin, trusted.identity.reference_key) == ("source", "TA100")
    assert is_usable(trusted)
    # The same words written by a seller prove nothing.
    assert listing(matcher, "Montre Testora", **fields).identity is None


def test_the_catalogue_prevails_over_the_source(matcher: CatalogMatcher) -> None:
    fields = {"brand_hint": "Seiko", "reference_hint": "SRPD55K1", "collection_hint": "Seiko 5 Sports"}
    identity = listing(matcher, "Montre Seiko 5 Sports", identity_from_source=True, **fields).identity
    assert identity is not None
    assert (identity.origin, identity.reference_display, identity.collection) == ("catalog", "SRPD55", "Seiko 5 Sports")
