import csv
import json
from datetime import timedelta
from pathlib import Path

import pytest
from sqlalchemy import select
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.exports.public import Availability, Envelope, build_exports, write_exports
from cadran.models import DataOrigin
from cadran.monitoring.health import measure_health
from cadran.storage.database import MixedOriginError
from cadran.storage.schema import PriceStatisticRow, PublicationRow, SourceRow
from tests.conftest import NOW
from tests.integration.conftest import Harness

NAMES = ("market_overview", "brands_summary", "reference_prices", "data_freshness", "pipeline_status")


def build(harness: Harness, contracts: ContractRegistry, catalog: Catalog, **options: object) -> dict[str, Envelope]:
    with Session(harness.engine) as session:
        health = measure_health(session, contracts, harness.settings, harness.now)
        defaults = {"origin": DataOrigin.SYNTHETIC, "max_age_days": 45}
        return build_exports(session, contracts, catalog, health, harness.now, **{**defaults, **options})  # type: ignore[arg-type]


def altered(contracts: ContractRegistry, code: str, **changes: object) -> ContractRegistry:
    contract = SourceContract.model_validate(contracts[code].model_dump() | changes)
    return contracts.including(contract)


def test_statistics_are_computed_by_source_and_price_type(harness: Harness) -> None:
    harness.run()
    with Session(harness.engine) as session:
        rows = session.execute(
            select(SourceRow.code, PriceStatisticRow).join(SourceRow, SourceRow.id == PriceStatisticRow.source_id)
        ).all()
    overall = {(code, row.price_type): row for code, row in rows if row.scope_type == "all"}
    # eBay is collected in this test, but its contract refuses the analysis of prices.
    assert set(overall) == {
        ("mywatchprices", "retail_list"),
        ("galerie_des_montres", "retail_offer"),
        ("partner-synthetic", "asking"),
    }
    prices = overall["mywatchprices", "retail_list"]
    assert (prices.listings, prices.min_eur, prices.q1_eur, prices.median_eur) == (6, 100, 225, 300)
    assert (float(prices.q3_eur or 0), float(prices.max_eur or 0)) == (375, 499.9)
    retail = overall["galerie_des_montres", "retail_offer"]
    assert (retail.status, retail.listings, retail.median_eur) == ("insufficient_data", 3, None)


def test_every_file_has_the_same_envelope(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    harness.run()
    exports = build(harness, contracts, catalog)
    assert tuple(exports) == NAMES
    for name, envelope in exports.items():
        assert envelope.name == name
        assert envelope.data_origin is DataOrigin.SYNTHETIC
        assert envelope.generated_at == NOW
        assert envelope.perimeter
        assert envelope.warning
    overview = exports["market_overview"]
    assert overview.status is Availability.PARTIAL
    assert set(overview.price_nature) == {"asking", "retail_list", "retail_offer"}
    assert {source.source_id for source in overview.sources} == {
        "galerie_des_montres",
        "mywatchprices",
        "partner-synthetic",
    }
    assert all(source.attribution and source.license for source in overview.sources)


def test_nothing_from_a_closed_source_is_published(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    exports = build(harness, contracts, catalog)
    text = "".join(envelope.model_dump_json() for name, envelope in exports.items() if name != "pipeline_status")
    assert "ebay" not in text
    assert "SYNTHETIC0" not in text
    # The partner accepts aggregates and refuses that its individual prices are shown.
    assert "example.invalid/p1" not in text
    assert "partner-synthetic" in text


def test_individual_prices_need_the_right_to_display(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()

    def priced(exports: dict[str, Envelope]) -> list[str]:
        return [reference["watch_id"] for reference in exports["reference_prices"].data if reference["prices"]]

    exports = build(harness, contracts, catalog)
    assert priced(exports) == ["seiko-srpd55"]
    assert exports["reference_prices"].status is Availability.PARTIAL
    assert len(exports["reference_prices"].data) == len(catalog.watches)
    closed = altered(contracts, "mywatchprices", public_display_allowed="unknown", redistribution_allowed="unknown")
    exports = build(harness, closed, catalog)
    assert priced(exports) == []
    assert exports["reference_prices"].status is Availability.UNAVAILABLE


def test_a_withdrawn_permission_is_respected_before_the_next_collection(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    closed = altered(contracts, "mywatchprices", public_aggregation_allowed="denied")
    exports = build(harness, closed, catalog)
    assert "mywatchprices" not in exports["market_overview"].model_dump_json()
    assert "mywatchprices" not in exports["data_freshness"].model_dump_json()


def test_without_data_the_files_say_so(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    exports = build(harness, contracts, catalog)
    for envelope in exports.values():
        assert envelope.status is Availability.UNAVAILABLE
        assert envelope.data_as_of is None
        assert envelope.observations == 0
    assert exports["market_overview"].data == []
    assert all(reference["status"] == "unavailable" for reference in exports["reference_prices"].data)


def test_old_statistics_are_not_published_as_current(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=60)
    exports = build(harness, contracts, catalog)
    assert exports["market_overview"].status is Availability.UNAVAILABLE
    assert exports["reference_prices"].status is Availability.UNAVAILABLE


def test_synthetic_data_is_never_exported_as_real(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    with pytest.raises(MixedOriginError):
        build(harness, contracts, catalog, origin=DataOrigin.REAL)


def test_files_are_written_and_the_publication_recorded(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog, tmp_path: Path
) -> None:
    harness.run()
    directory = tmp_path / "public"
    with Session(harness.engine) as session:
        checksums = write_exports(session, build(harness, contracts, catalog), directory, harness.now)
        publication = session.scalars(select(PublicationRow)).one()
        assert (publication.files, publication.data_as_of) == (checksums, NOW.date())
    assert {path.name for path in directory.iterdir()} == set(checksums)
    overview = json.loads((directory / "market_overview.json").read_text(encoding="utf-8"))
    assert overview["data"][0]["status"] == "insufficient_data"
    with (directory / "reference_prices.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert (rows[0]["watch_id"], rows[0]["price_eur"], rows[-1]["price_eur"]) == ("seiko-srpd55", "300.0", "")
    assert "(test)" not in rows[0]["price_label"]
    with (directory / "brands_summary.csv").open(encoding="utf-8", newline="") as stream:
        brands = {(row["source_id"], row["level"], row["brand"]): row for row in csv.DictReader(stream)}
    assert brands["mywatchprices", "brand", "Testora"]["median_eur"] == "300.0"
    assert brands["mywatchprices", "brand", "Seiko"]["median_eur"] == ""
