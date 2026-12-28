from datetime import date

import httpx
import pytest

from cadran.collectors.base import MalformedResponseError
from cadran.collectors.product_sheets.galerie_des_montres import GalerieDesMontresCollector
from cadran.collectors.product_sheets.mywatchprices import MyWatchPricesCollector
from cadran.models import ItemKind, PriceType
from tests.conftest import FIXTURES, NOW

URL = "https://example.invalid/file.csv"


def answer(name: str) -> httpx.Response:
    # The published files start with a byte order mark.
    return httpx.Response(200, content=b"\xef\xbb\xbf" + (FIXTURES / name).read_bytes())


def test_mywatchprices(fetchers) -> None:
    result = MyWatchPricesCollector(fetchers(answer("mywatchprices.csv")), URL).fetch(NOW)
    assert (len(result.listings), result.duplicates, result.fetched_at) == (7, 0, NOW)
    assert [record.reason for record in result.rejected] == ["row 8: invalid fields"]
    first, without_price = result.listings[0], result.listings[5]
    assert (first.external_id, first.title) == ("Testora:TA-100", "Testora Alpha TA-100")
    assert (first.price_text, first.currency_text, first.price_type) == ("100", "EUR", PriceType.RETAIL_LIST)
    assert (first.price_dated_on, first.collection_hint) == (date(2026, 1, 14), "Alpha")
    assert (first.kind_hint, first.identity_from_source) == (ItemKind.WATCH, True)
    # A watch without a price is kept: the absence of a price is information too.
    assert (without_price.price_text, without_price.currency_text, without_price.price_dated_on) == (None, None, None)


def test_an_earlier_edition_is_read_from_its_own_address(fetchers) -> None:
    http = fetchers(answer("mywatchprices-archive.csv"))
    MyWatchPricesCollector(http, URL).fetch(NOW, url="https://example.invalid/archive.csv")
    assert [str(request.url) for request in fetchers.requests] == ["https://example.invalid/archive.csv"]


def test_galerie_des_montres(fetchers) -> None:
    result = GalerieDesMontresCollector(fetchers(answer("galerie_des_montres.csv")), URL).fetch(NOW)
    prices = {listing.external_id: listing.price_text for listing in result.listings}
    # The reduced price when there is one, otherwise the public price.
    assert prices == {"Testora:TA-100": "89.90", "Testora:TA-300": "299.00", "Voidex:V/1": "149.90"}
    assert {listing.price_type for listing in result.listings} == {PriceType.RETAIL_OFFER}
    assert result.duplicates == 1
    # One reference with two prices: neither is chosen, both are reported.
    assert [record.external_id for record in result.rejected] == ["Testora:TA-400"] * 2


@pytest.mark.parametrize(
    ("payload", "message"),
    [
        (b"", "missing columns"),
        (b"marque;reference\nA;B\n", "missing columns: collection, fiche"),
        (b"marque;modele;collection;reference;prix_public_eur;prix_public_verifie;fiche\n", "no row"),
        (b"\xff\xfe\x00", "unreadable"),
        (b"<html><body>Maintenance</body></html>", "missing columns"),
    ],
)
def test_an_unexpected_file_stops_the_collection(fetchers, payload: bytes, message: str) -> None:
    with pytest.raises(MalformedResponseError, match=message):
        MyWatchPricesCollector(fetchers(httpx.Response(200, content=payload)), URL).fetch(NOW)


def test_an_unreadable_date_rejects_the_row_only(fetchers) -> None:
    content = (FIXTURES / "mywatchprices.csv").read_text(encoding="utf-8").replace("2026-01-13", "hier")
    result = MyWatchPricesCollector(fetchers(httpx.Response(200, text=content)), URL).fetch(NOW)
    assert "Testora:TB-500" not in {listing.external_id for listing in result.listings}
    assert len(result.rejected) == 2
