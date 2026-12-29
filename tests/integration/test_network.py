"""Real requests to the six open sources. Left out by default: ``pytest -m network``."""

from datetime import UTC, datetime, timedelta

import httpx
import pytest

from cadran.collectors.auction_results.collector import AuctionResultsCollector
from cadran.collectors.base import HttpFetcher
from cadran.collectors.ecb.collector import EcbCollector
from cadran.collectors.product_sheets.galerie_des_montres import GalerieDesMontresCollector
from cadran.collectors.product_sheets.mywatchprices import MyWatchPricesCollector
from cadran.collectors.published_medians.collector import PublishedMediansCollector
from cadran.collectors.wikidata.collector import BRAND_ENTITIES, WikidataCollector
from cadran.config.settings import Settings
from cadran.contracts.registry import load_contracts
from cadran.models import PriceType

pytestmark = pytest.mark.network


@pytest.fixture
def http():
    with httpx.Client(headers={"User-Agent": Settings().user_agent}, timeout=30) as client:
        yield HttpFetcher(client)


def test_ecb_publishes_recent_rates(http: HttpFetcher) -> None:
    rates = EcbCollector(http).fetch()
    assert {"USD", "GBP", "CHF", "JPY"} <= {rate.currency for rate in rates}
    assert (datetime.now(UTC).date() - max(rate.rate_date for rate in rates)).days <= 5


def test_ecb_history_covers_the_oldest_sales(http: HttpFetcher) -> None:
    since = datetime.now(UTC).date() - timedelta(days=400)
    dates = {rate.rate_date for rate in EcbCollector(http).fetch_history(since)}
    assert (datetime.now(UTC).date() - min(dates)).days >= 365
    assert len(dates) >= 200


def test_auction_results_keep_their_structure(http: HttpFetcher) -> None:
    url = load_contracts(Settings().contracts_dir)["mostexpensivewatches"].access_url
    batch = AuctionResultsCollector(http, url).fetch(datetime.now(UTC))
    assert len(batch.listings) >= 200
    documented = {PriceType.AUCTION_RESULT, PriceType.SOLD, PriceType.HAMMER_WITH_FEES}
    assert {listing.price_type for listing in batch.listings} <= documented
    assert all(listing.price_dated_on for listing in batch.listings)


def test_the_latest_medians_keep_their_structure(http: HttpFetcher) -> None:
    collector = PublishedMediansCollector(http, load_contracts(Settings().contracts_dir)["timepiecehunter"].access_url)
    names = collector.editions()
    assert "2026-12" in names
    edition = collector.fetch(names[-1])
    assert len(edition.references) >= 100
    assert not edition.rejected


def test_wikidata_describes_the_five_brands(http: HttpFetcher) -> None:
    collector = WikidataCollector(http)
    assert {brand.brand for brand in collector.fetch_brands()} == set(BRAND_ENTITIES)
    assert collector.fetch_models()


@pytest.mark.parametrize(
    ("source", "collector", "price_type", "minimum"),
    [
        ("mywatchprices", MyWatchPricesCollector, PriceType.RETAIL_LIST, 300),
        ("galerie_des_montres", GalerieDesMontresCollector, PriceType.RETAIL_OFFER, 5000),
    ],
)
def test_open_price_files_keep_their_structure(http: HttpFetcher, source, collector, price_type, minimum) -> None:
    batch = collector(http, load_contracts(Settings().contracts_dir)[source].access_url).fetch(datetime.now(UTC))
    priced = [listing for listing in batch.listings if listing.price_text]
    assert len(priced) >= minimum
    assert {listing.price_type for listing in batch.listings} == {price_type}
    assert {listing.currency_text for listing in priced} == {"EUR"}
