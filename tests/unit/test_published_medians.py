from datetime import date
from decimal import Decimal

import httpx
import pytest

from cadran.collectors.base import MalformedResponseError, SuspiciousBatchError
from cadran.collectors.published_medians.collector import WORLD, PublishedMediansCollector, parse_edition
from tests.conftest import FIXTURES

URL = "https://huggingface.co/datasets/synthetic/medians"
HEADER = (
    "reference,model,country_code,country,listings,sources,median_asking_usd,worldwide_median_usd,gap_percent,"
    "snapshot_date"
)


def file(*rows: str) -> bytes:
    return "\n".join([HEADER, *rows, ""]).encode()


def enough(count: int = 40) -> list[str]:
    """Valid rows, so that one bad row stays an exception."""
    return [f"{100000 + rank},Datejust,DE,Germany,5,2,1000,1000,0,2026-01-12" for rank in range(count)]


def test_an_edition_holds_medians_by_country_and_worldwide() -> None:
    edition = parse_edition("2026-01", (FIXTURES / "medians/2026-01/reference_country_prices.csv").read_bytes())
    assert (edition.snapshot_on, edition.received, edition.rejected) == (date(2026, 1, 12), 9, ())
    assert edition.references == {"126610LN", "99990", "124060"}
    values = {(item.reference, item.area): item for item in edition.medians}
    assert len(values) == 12
    world, france = values["126610LN", WORLD], values["126610LN", "FR"]
    # The file does not say how many listings the worldwide median rests on: CADRAN does not guess it.
    assert (world.amount, world.listings, world.sellers) == (Decimal(10400), None, None)
    assert (france.amount, france.listings, france.sellers) == (Decimal(11200), 7, 2)


def test_the_editions_are_the_monthly_folders(fetchers) -> None:
    listing = [{"type": "directory", "path": name} for name in ("2026-01", "2025-12", "notes", "2026-13", ".git")]
    collector = PublishedMediansCollector(fetchers(httpx.Response(200, json=listing)), URL)
    assert collector.editions() == ("2025-12", "2026-01")
    assert str(fetchers.requests[0].url) == "https://huggingface.co/api/datasets/synthetic/medians/tree/main"


@pytest.mark.parametrize("answer", [{"error": "not found"}, [], [{"path": "README.md"}]])
def test_a_data_set_without_edition_stops_the_collection(fetchers, answer: object) -> None:
    with pytest.raises(MalformedResponseError):
        PublishedMediansCollector(fetchers(httpx.Response(200, json=answer)), URL).editions()


@pytest.mark.parametrize(
    ("row", "reason"),
    [
        ("126610LN,Submariner,DE,Germany,4,2,1000,1000,0,2026-01-12", "fewer listings"),
        ("126610LN,Submariner,DE,Germany,5,6,1000,1000,0,2026-01-12", "fewer listings"),
        ("126610LN,Submariner,DE,Germany,5,2,0,1000,-100,2026-01-12", "not positive"),
        ("126610LN,Submariner,DE,Germany,5,2,2000,1000,100,2026-01-12", "outside the range"),
        ("126610LN,Submariner,DE,Germany,5,2,1100,1000,5,2026-01-12", "gap different"),
        ("126610LN,Submariner,DE,Germany,five,2,1000,1000,0,2026-01-12", "invalid literal"),
        ("126610LN,Submariner,DE,Germany,5,2,abc,1000,0,2026-01-12", "invalid number"),
        ("126610LN,Submariner,Germany,DE,5,2,1000,1000,0,2026-01-12", "unreadable country"),
        ("=1+1,Submariner,DE,Germany,5,2,1000,1000,0,2026-01-12", "unreadable reference"),
        ("100000,Datejust,DE,Germany,5,2,1000,1000,0,2026-01-12", "repeated"),
    ],
)
def test_a_row_that_breaks_the_stated_rules_is_refused(row: str, reason: str) -> None:
    edition = parse_edition("2026-01", file(*enough(), row))
    assert len(edition.rejected) == 1
    assert reason in edition.rejected[0].reason
    assert "126610LN" not in edition.references


def test_two_worldwide_medians_for_one_reference_are_both_refused() -> None:
    rows = [
        "126610LN,Submariner,DE,Germany,5,2,1000,1000,0,2026-01-12",
        "126610LN,Submariner,FR,France,5,2,1000,1100,-9.1,2026-01-12",
    ]
    edition = parse_edition("2026-01", file(*enough(), *rows))
    assert [record.reason for record in edition.rejected] == ["several worldwide medians"]
    assert ("126610LN", WORLD) not in {(item.reference, item.area) for item in edition.medians}


def test_many_bad_rows_refuse_the_whole_edition() -> None:
    bad = [f"{200000 + rank},Datejust,DE,Germany,1,1,1000,1000,0,2026-01-12" for rank in range(5)]
    with pytest.raises(SuspiciousBatchError, match="5 rows out of 45"):
        parse_edition("2026-01", file(*enough(), *bad))


@pytest.mark.parametrize(
    ("name", "payload", "error"),
    [
        ("2026-02", file(*enough()), SuspiciousBatchError),  # the folder and the rows disagree
        ("2026-01", file(*enough(), "126610LN,S,DE,G,5,2,1,1,0,2026-01-13"), SuspiciousBatchError),
        ("2026-01", file("126610LN,S,DE,G,5,2,1,1,0,yesterday"), MalformedResponseError),
        ("2026-01", b"<html>maintenance</html>", MalformedResponseError),
        ("2026-01", file(), MalformedResponseError),
    ],
)
def test_an_edition_must_be_the_one_announced(name: str, payload: bytes, error: type[Exception]) -> None:
    with pytest.raises(error):
        parse_edition(name, payload)
