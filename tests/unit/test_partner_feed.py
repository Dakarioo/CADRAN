"""The export of a supplier, read through its configuration. Every file here is invented."""

import json
import os
import shutil
from datetime import timedelta
from pathlib import Path

import pytest

from cadran.collectors.base import MalformedResponseError, StaleFeedError
from cadran.collectors.partner_feed.collector import PartnerFeedCollector
from cadran.config.settings import PROJECT_ROOT
from cadran.contracts.policy import Use, is_allowed
from cadran.contracts.registry import read_contract
from cadran.matching.matcher import CatalogMatcher
from cadran.models import ItemKind, PriceType
from cadran.normalization.attributes import ConditionGrade
from cadran.normalization.fx import RateTable
from cadran.pipelines.transform import normalize
from tests.conftest import NOW

EXAMPLE = PROJECT_ROOT / "docs" / "partnerships" / "example"
NAME = "partner-exemple"


@pytest.fixture
def inbox(tmp_path: Path) -> Path:
    return tmp_path / "inbox"


def drop(inbox: Path, suffix: str, content: str, **config: object) -> PartnerFeedCollector:
    """Put an export written one day before ``NOW`` in the inbox, with its configuration."""
    inbox.mkdir(exist_ok=True)
    feed = inbox / f"{NAME}{suffix}"
    feed.write_text(content, encoding="utf-8")
    written = (NOW - timedelta(days=1)).timestamp()
    os.utime(feed, (written, written))
    if config:
        (inbox / f"{NAME}.feed.json").write_text(json.dumps(config), encoding="utf-8")
    return PartnerFeedCollector(inbox, NAME, clock=lambda: NOW)


def test_the_example_given_to_suppliers_is_read_as_documented(tmp_path: Path) -> None:
    inbox = Path(shutil.copytree(EXAMPLE / "inbox", tmp_path / "inbox"))
    result = PartnerFeedCollector(inbox, NAME, clock=lambda: NOW).fetch()
    first, second, third = result.listings
    assert (first.external_id, first.price_text, first.currency_text) == ("EX-001", "1111", "EUR")
    assert (first.condition_text, first.condition_hint) == ("Grade B", ConditionGrade.VERY_GOOD)
    assert (first.production_year, first.has_box, first.has_papers) == (2022, True, True)
    assert (second.has_box, second.has_papers) == (False, None)  # "non précisé" is not "non"
    assert (third.production_year, third.price_type) == (None, PriceType.ASKING)
    assert result.rejected == ()


def test_the_example_contract_authorises_nothing() -> None:
    contract = read_contract(EXAMPLE / "contracts" / f"{NAME}.json")
    assert not any(is_allowed(contract, use, NOW.date()) for use in Use)


def test_nested_json_and_constants(inbox: Path) -> None:
    content = {
        "data": {"items": [{"id": 7, "name": "Montre", "price": {"amount": 120.5, "currency": "CHF"}, "box": True}]}
    }
    feed = drop(
        inbox,
        ".json",
        json.dumps(content),
        format="json",
        records="data/items",
        fields={
            "external_id": "id",
            "title": "name",
            "price_text": "price/amount",
            "currency_text": "price/currency",
            "has_box": "box",
        },
        constants={"price_type": "sold", "country": "CH"},
    )
    (listing,) = feed.fetch().listings
    assert (listing.external_id, listing.price_text, listing.currency_text) == ("7", "120.5", "CHF")
    assert (listing.price_type, listing.country, listing.has_box) == (PriceType.SOLD, "CH", True)


def test_prices_are_dated_by_the_file_not_by_the_reading(inbox: Path) -> None:
    fields = {"external_id": "id", "title": "titre"}
    feed = drop(inbox, ".csv", "id;titre\nA;Montre\nA;Montre\n;Montre\n", format="csv", delimiter=";", fields=fields)
    result = feed.fetch()
    assert result.fetched_at == NOW - timedelta(days=1)
    assert (len(result.listings), result.duplicates, len(result.rejected)) == (1, 1, 1)
    assert result.columns == ("id", "titre")
    late = PartnerFeedCollector(inbox, NAME, clock=lambda: NOW + timedelta(days=10))
    with pytest.raises(StaleFeedError, match="limit of 7 days"):
        late.fetch()


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"fields": {"external_id": "id"}}, "without a column: title"),
        ({"fields": {"external_id": "id", "title": "t", "seller": "s"}}, "unknown fields: seller"),
        ({"fields": {"external_id": "id", "title": "t", "price_type": "p"}}, "one nature"),
        ({"constants": {"price_type": "bargain"}}, "bargain"),
        ({"conditions": {"A": "perfect"}}, "Input should be"),
        ({"licence": "granted"}, "Extra inputs"),
        ({"format": "json"}, "announces json"),
    ],
)
def test_a_wrong_configuration_is_refused_before_any_reading(
    inbox: Path, changes: dict[str, object], message: str
) -> None:
    config = {"format": "csv", "fields": {"external_id": "id", "title": "t"}, **changes}
    with pytest.raises(MalformedResponseError, match=message):
        drop(inbox, ".csv", "id,t\nA,Montre\n", **config).fetch()


@pytest.mark.parametrize(
    ("content", "records", "message"),
    [
        ('<!DOCTYPE a [<!ENTITY e "x">]><stock><m id="1"/></stock>', "stock/m", "refused"),
        ("<stock><m id='1'></stock>", "stock/m", "unreadable"),
        ("<stock><m id='1'/></stock>", "catalog/m", "no record at"),
        ("<stock><m id='1'/></stock>", "", "no record at"),
    ],
)
def test_a_hostile_or_broken_xml_is_refused(inbox: Path, content: str, records: str, message: str) -> None:
    fields = {"external_id": "@id", "title": "t"}
    with pytest.raises(MalformedResponseError, match=message):
        drop(inbox, ".xml", content, format="xml", records=records, fields=fields).fetch()


def test_xml_without_configuration_is_refused(inbox: Path) -> None:
    with pytest.raises(MalformedResponseError, match="needs a configuration"):
        drop(inbox, ".xml", "<stock/>").fetch()


def test_an_accessory_of_a_supplier_never_enters_the_watch_statistics(tmp_path: Path, matcher: CatalogMatcher) -> None:
    inbox = Path(shutil.copytree(EXAMPLE / "inbox", tmp_path / "inbox"))
    raws = PartnerFeedCollector(inbox, NAME, clock=lambda: NOW).fetch().listings
    results = [normalize(raw, matcher, RateTable([], max_age_days=5), NOW.date()) for raw in raws]
    assert [result.classification.kind for result in results] == [ItemKind.WATCH, ItemKind.WATCH, ItemKind.PART]
    assert [result.match.watch_id for result in results] == ["rolex-124060", "tissot-t1374071104100", None]
    assert results[0].condition is ConditionGrade.VERY_GOOD
