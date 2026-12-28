"""Real requests to the two open sources. Left out by default: ``pytest -m network``."""

from datetime import UTC, datetime

import httpx
import pytest

from cadran.collectors.base import HttpFetcher
from cadran.collectors.ecb.collector import EcbCollector
from cadran.collectors.wikidata.collector import BRAND_ENTITIES, WikidataCollector
from cadran.config.settings import Settings

pytestmark = pytest.mark.network


@pytest.fixture
def http():
    with httpx.Client(headers={"User-Agent": Settings().user_agent}, timeout=30) as client:
        yield HttpFetcher(client)


def test_ecb_publishes_recent_rates(http: HttpFetcher) -> None:
    rates = EcbCollector(http).fetch()
    assert {"USD", "GBP", "CHF", "JPY"} <= {rate.currency for rate in rates}
    assert (datetime.now(UTC).date() - max(rate.rate_date for rate in rates)).days <= 5


def test_wikidata_describes_the_five_brands(http: HttpFetcher) -> None:
    collector = WikidataCollector(http)
    assert {brand.brand for brand in collector.fetch_brands()} == set(BRAND_ENTITIES)
    assert collector.fetch_models()
