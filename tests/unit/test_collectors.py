import json
from datetime import UTC, date, datetime
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from pydantic import SecretStr

from cadran.collectors.base import MalformedResponseError, QuotaExhaustedError, SourceNotConfiguredError
from cadran.collectors.ebay.collector import EbayCollector
from cadran.collectors.ecb.collector import EcbCollector, parse_rates
from cadran.collectors.partner_feed.collector import PartnerFeedCollector
from cadran.collectors.wikidata.collector import WikidataCollector, parse_brands, parse_models
from cadran.models import PriceType
from tests.conftest import FIXTURES, NOW

TOKEN = httpx.Response(200, json={"access_token": "synthetic-token", "expires_in": 7200})


# --- ECB


def test_ecb_rates(fetchers) -> None:
    rates = EcbCollector(
        fetchers(httpx.Response(200, content=(FIXTURES / "eurofxref-hist-90d.xml").read_bytes()))
    ).fetch()
    dollars = {rate.rate_date: rate.rate for rate in rates if rate.currency == "USD"}
    assert dollars == {date(2026, 1, 14): Decimal("1.2500"), date(2026, 1, 13): Decimal("1.0000")}


@pytest.mark.parametrize(
    "payload",
    [
        b"not xml",
        b"<empty/>",
        b'<!DOCTYPE x [<!ENTITY a "b">]><x/>',
        (FIXTURES / "eurofxref-hist-90d.xml").read_bytes().replace(b'rate="1.2500"', b'rate="-1"'),
        (FIXTURES / "eurofxref-hist-90d.xml").read_bytes().replace(b'rate="1.2500"', b'rate="N/A"'),
        (FIXTURES / "eurofxref-hist-90d.xml").read_bytes().replace(b"2026-01-14", b"yesterday"),
    ],
)
def test_ecb_refuses_an_unexpected_document(payload: bytes) -> None:
    with pytest.raises(MalformedResponseError):
        parse_rates(payload)


# --- Wikidata


def test_wikidata_merges_rows_and_drops_contradictory_years(fetchers) -> None:
    payload = json.loads((FIXTURES / "wikidata_brands.json").read_text(encoding="utf-8"))
    rolex, omega = WikidataCollector(fetchers(httpx.Response(200, json=payload))).fetch_brands()
    assert (rolex.brand, rolex.inception_year, rolex.countries) == ("Rolex", 1901, ("Testland",))
    assert (omega.brand, omega.inception_year) == ("Omega", None)  # two dates in the fixture


def test_wikidata_models_ignore_unknown_brands_and_missing_labels() -> None:
    def uri(entity: str) -> dict[str, str]:
        return {"type": "uri", "value": f"http://www.wikidata.org/entity/{entity}"}

    def row(brand: str, model: str, label: str) -> dict[str, object]:
        return {"brand": uri(brand), "model": uri(model), "modelLabel": {"type": "literal", "value": label}}

    rows = [row("Q62288", "Q1", "Synthetic model"), row("Q999", "Q2", "Other brand"), row("Q62288", "Q3", "Q3")]
    models = parse_models({"results": {"bindings": rows}})
    assert [(model.brand, model.wikidata_id) for model in models] == [("Rolex", "Q1")]


@pytest.mark.parametrize("payload", [{}, [], {"results": None}, {"results": {"bindings": []}}])
def test_wikidata_refuses_an_unexpected_structure(payload: object) -> None:
    with pytest.raises(MalformedResponseError):
        parse_brands(payload)


# --- eBay


def ebay(http, **options) -> EbayCollector:
    defaults = {
        "client_id": SecretStr("synthetic-id"),
        "client_secret": SecretStr("synthetic-secret"),
        "usage_approved": True,
        "clock": lambda: NOW,
    }
    return EbayCollector(http, **{**defaults, **options})


def item(number: int, **fields: object) -> dict[str, object]:
    return {
        "itemId": f"v1|{number}|0",
        "title": f"Synthetic watch {number}",
        "price": {"value": "100.00", "currency": "EUR"},
        "buyingOptions": ["FIXED_PRICE"],
        "seller": {"username": "synthetic_seller"},
        **fields,
    }


def page(*items: dict[str, object], following: str | None = None) -> httpx.Response:
    return httpx.Response(200, json={"total": len(items), "next": following, "itemSummaries": list(items)})


@pytest.mark.parametrize("options", [{"client_id": None}, {"client_secret": None}, {"usage_approved": False}])
def test_ebay_stays_closed_without_credentials_and_approval(fetchers, options: dict[str, object]) -> None:
    with pytest.raises(SourceNotConfiguredError):
        ebay(fetchers(TOKEN), **options)
    assert fetchers.requests == []


def test_ebay_sandbox_needs_no_production_approval(fetchers) -> None:
    ebay(fetchers(TOKEN, page()), usage_approved=False, environment="sandbox").fetch(["q"])
    assert {request.url.host for request in fetchers.requests} == {"api.sandbox.ebay.com"}


def test_ebay_follows_pages_and_asks_for_one_token(fetchers) -> None:
    http = fetchers(TOKEN, page(item(1), following="next"), page(item(2)), page(item(2), item(3)))
    result = ebay(http).fetch(["first", "second"])
    assert [listing.external_id for listing in result.listings] == ["v1|1|0", "v1|2|0", "v1|3|0"]
    assert not result.truncated
    token, *searches = fetchers.requests
    assert token.url.path == "/identity/v1/oauth2/token"
    assert [request.url.params["offset"] for request in searches] == ["0", "200", "0"]
    assert searches[0].headers["X-EBAY-C-MARKETPLACE-ID"] == "EBAY_FR"
    assert searches[0].headers["Authorization"] == "Bearer synthetic-token"


def test_ebay_reports_pages_left_behind(fetchers) -> None:
    assert ebay(fetchers(TOKEN, page(item(1), following="next")), max_pages=1).fetch(["q"]).truncated


def test_ebay_keeps_what_it_has_when_the_quota_runs_out(fetchers) -> None:
    result = ebay(fetchers(TOKEN, page(item(1)), httpx.Response(429))).fetch(["first", "second"])
    assert len(result.listings) == 1
    assert result.truncated


def test_ebay_fails_when_the_quota_leaves_nothing(fetchers) -> None:
    with pytest.raises(QuotaExhaustedError):
        ebay(fetchers(TOKEN, httpx.Response(429))).fetch(["q"])


def test_ebay_never_keeps_seller_data(fetchers) -> None:
    result = ebay(fetchers(TOKEN, page(item(1)))).fetch(["q"])
    assert "synthetic_seller" not in result.model_dump_json()


def test_ebay_separates_bids_from_asking_prices(fetchers) -> None:
    bid = item(1, buyingOptions=["AUCTION"], currentBidPrice={"value": "10.00", "currency": "EUR"})
    both = item(2, buyingOptions=["AUCTION", "FIXED_PRICE"])
    first, second = ebay(fetchers(TOKEN, page(bid, both))).fetch(["q"]).listings
    assert (first.price_type, first.price_text) == (PriceType.CURRENT_BID, "10.00")
    assert (second.price_type, second.price_text) == (PriceType.ASKING, "100.00")


def test_ebay_rejects_only_the_invalid_items(fetchers) -> None:
    result = ebay(fetchers(TOKEN, page({"itemId": "v1|9|0"}, item(1)))).fetch(["q"])
    assert len(result.listings) == 1
    assert [(record.external_id, record.reason) for record in result.rejected] == [("v1|9|0", "invalid fields: title")]


def test_ebay_errors_never_quote_the_token(fetchers) -> None:
    answer = httpx.Response(200, json={"access_token": "synthetic-token", "expires_in": "soon"})
    with pytest.raises(MalformedResponseError) as caught:
        ebay(fetchers(answer)).fetch(["q"])
    assert "synthetic-token" not in str(caught.value)
    assert caught.value.__cause__ is None


# --- Partner feed


def test_partner_feed(fixture_dir: Path) -> None:
    result = PartnerFeedCollector(fixture_dir / "inbox", clock=lambda: NOW).fetch()
    assert [listing.external_id for listing in result.listings] == [f"synthetic-partner:P-{n}" for n in range(1, 5)]
    assert [record.reason for record in result.rejected] == ["invalid fields: external_id"]
    assert result.fetched_at == datetime(2026, 1, 15, 5, 15, tzinfo=UTC)


def test_partner_feed_accepts_json_and_quoted_line_breaks(fixture_dir: Path) -> None:
    inbox = fixture_dir / "inbox"
    (inbox / "synthetic_partner.csv").write_text('external_id,title\nA,"Montre\nRolex"\n', encoding="utf-8")
    assert PartnerFeedCollector(inbox).fetch().listings[0].title == "Montre\nRolex"
    (inbox / "synthetic_partner.csv").unlink()
    (inbox / "synthetic_partner.json").write_text('[{"external_id": "B", "title": "Montre"}]', encoding="utf-8")
    assert len(PartnerFeedCollector(inbox).fetch().listings) == 1


def test_partner_feed_is_refused_without_authorisation(fixture_dir: Path) -> None:
    inbox = fixture_dir / "inbox"
    manifest = inbox / "synthetic_partner.manifest.json"
    content = json.loads(manifest.read_text(encoding="utf-8"))
    manifest.write_text(json.dumps({**content, "price_modeling_allowed": False}), encoding="utf-8")
    with pytest.raises(SourceNotConfiguredError, match="does not allow"):
        PartnerFeedCollector(inbox).fetch()
    manifest.write_text("{}", encoding="utf-8")
    with pytest.raises(MalformedResponseError, match="invalid manifest"):
        PartnerFeedCollector(inbox).fetch()
    manifest.unlink()
    with pytest.raises(SourceNotConfiguredError, match="missing"):
        PartnerFeedCollector(inbox).fetch()


def test_an_empty_inbox_is_not_an_error_of_the_source(tmp_path: Path) -> None:
    with pytest.raises(SourceNotConfiguredError, match="no authorised feed"):
        PartnerFeedCollector(tmp_path).fetch()
