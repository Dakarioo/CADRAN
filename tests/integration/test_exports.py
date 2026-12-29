import csv
import json
from datetime import timedelta
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from cadran.catalog.models import Catalog
from cadran.config.settings import PROJECT_ROOT
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.exports.models import EXPORTS, SCHEMA_VERSION, Availability, Envelope
from cadran.exports.public import build_exports
from cadran.exports.writer import json_schemas, write_exports
from cadran.models import DataOrigin
from cadran.storage.database import MixedOriginError
from cadran.storage.schema import ListingRow, PriceStatisticRow, PublicationRow, SourceRow
from tests.conftest import NOW
from tests.integration.conftest import Harness

NAMES = tuple(model.model_fields["name"].default for model in EXPORTS)
SCHEMAS = PROJECT_ROOT / "schemas" / "exports" / SCHEMA_VERSION


def build(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog, origin: DataOrigin = DataOrigin.SYNTHETIC
) -> dict[str, Envelope]:
    with Session(harness.engine) as session:
        return build_exports(session, contracts, catalog, harness.settings, harness.now, origin=origin)


def as_json(exports: dict[str, Envelope], name: str) -> dict:
    return json.loads(exports[name].model_dump_json())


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
        ("mostexpensivewatches", "auction_result"),
        ("mostexpensivewatches", "hammer_with_fees"),
        ("mostexpensivewatches", "sold"),
        ("partner-synthetic", "asking"),
    }
    prices = overall["mywatchprices", "retail_list"]
    assert (prices.listings, prices.min_eur, prices.q1_eur, prices.median_eur) == (6, 100, 225, 300)
    assert (float(prices.q3_eur or 0), float(prices.max_eur or 0)) == (375, 499.9)
    assert float(prices.dispersion or 0) == 0.5
    retail = overall["galerie_des_montres", "retail_offer"]
    assert (retail.status, retail.listings, retail.median_eur) == ("insufficient_data", 3, None)
    categories = {row.scope_key: row.listings for code, row in rows if row.scope_type == "category"}
    assert categories == {"dress": 3, "casual": 2, "diver": 1}
    countries = {row.scope_key for _, row in rows if row.scope_type == "country"}
    assert {"FR", "US", "CH", "GB"} >= countries >= {"CH", "FR", "GB"}


def test_every_file_has_the_same_envelope(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    harness.run()
    exports = build(harness, contracts, catalog)
    assert tuple(exports) == NAMES
    for name, envelope in exports.items():
        assert (envelope.name, envelope.schema_version) == (name, SCHEMA_VERSION)
        assert envelope.data_origin is DataOrigin.SYNTHETIC
        assert envelope.generated_at == NOW
        assert envelope.perimeter
        assert envelope.methodology
        assert envelope.warning
    overview = exports["market_overview"]
    assert overview.status is Availability.PARTIAL
    assert set(overview.price_nature) == {
        "asking",
        "auction_result",
        "hammer_with_fees",
        "retail_list",
        "retail_offer",
        "sold",
    }
    assert {source.source_id for source in overview.sources} == {
        "galerie_des_montres",
        "mostexpensivewatches",
        "mywatchprices",
        "partner-synthetic",
    }
    assert all(source.attribution and source.license for source in overview.sources)
    # What a source leaves out by construction travels with its statistics.
    assert any(text.startswith("mostexpensivewatches : Résultats") for text in overview.restrictions)


def test_each_statistic_states_what_it_is_worth(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    complete = altered(contracts, "mywatchprices", coverage_limits=None)

    def states(registry: ContractRegistry) -> dict[str, str]:
        rows = as_json(build(harness, registry, catalog), "market_overview")["data"]["statistics"]
        return {row["source_id"]: row["status"] for row in rows}

    assert states(contracts)["mywatchprices"] == "partial"
    assert states(contracts)["galerie_des_montres"] == "insufficient_data"
    assert states(complete)["mywatchprices"] == "available"
    harness.now = NOW + timedelta(days=5)
    assert states(complete)["mywatchprices"] == "stale"
    closed = as_json(build(harness, contracts, catalog), "source_coverage")["data"]["closed"]
    assert {row["source_id"]: row["status"] for row in closed} == {
        "ebay": "not_authorized",
        "watchcharts": "not_authorized",
    }


def test_nothing_from_a_closed_source_is_published(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    exports = build(harness, contracts, catalog)
    text = "".join(
        envelope.model_dump_json()
        for name, envelope in exports.items()
        if name not in ("pipeline_status", "source_coverage")
    )
    assert "ebay" not in text
    assert "SYNTHETIC0" not in text
    # The partner accepts aggregates and refuses that its individual prices are shown.
    assert "example.invalid/p1" not in text
    assert "partner-synthetic" in text


def test_a_partner_that_publishes_nothing_is_never_named(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    private = altered(contracts, "partner-synthetic", public_aggregation_allowed="denied")
    exports = build(harness, private, catalog)
    assert "partner" not in "".join(envelope.model_dump_json() for envelope in exports.values()).casefold()


def test_individual_prices_need_the_right_to_display(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()

    def priced(exports: dict[str, Envelope]) -> list[str]:
        return [row["watch_id"] for row in as_json(exports, "reference_prices")["data"] if row["prices"]]

    exports = build(harness, contracts, catalog)
    assert priced(exports) == ["seiko-srpd55"]
    assert exports["reference_prices"].status is Availability.PARTIAL
    assert len(as_json(exports, "reference_prices")["data"]) == len(catalog.watches)
    assert [row["watch_id"] for row in as_json(exports, "price_history")["data"]["references"]] == ["seiko-srpd55"]
    closed = altered(contracts, "mywatchprices", public_display_allowed="unknown", redistribution_allowed="unknown")
    exports = build(harness, closed, catalog)
    assert priced(exports) == []
    assert exports["reference_prices"].status is Availability.INSUFFICIENT_DATA
    assert as_json(exports, "price_history")["data"]["references"] == []
    assert as_json(exports, "price_comparison")["data"]["references"] == []


def test_a_withdrawn_permission_is_respected_before_the_next_collection(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    closed = altered(contracts, "mywatchprices", public_aggregation_allowed="denied")
    exports = build(harness, closed, catalog)
    for name in ("market_overview", "brands_summary", "price_comparison", "data_freshness"):
        assert "mywatchprices" not in exports[name].model_dump_json()
    assert as_json(exports, "price_history")["data"]["series"] == []
    assert "mywatchprices" in {row["source_id"] for row in as_json(exports, "source_coverage")["data"]["closed"]}


def test_without_data_the_files_say_so(harness: Harness, contracts: ContractRegistry, catalog: Catalog) -> None:
    exports = build(harness, contracts, catalog)
    for envelope in exports.values():
        assert envelope.status is Availability.INSUFFICIENT_DATA
        assert envelope.data_as_of is None
        assert envelope.observations == 0
    assert as_json(exports, "market_overview")["data"]["statistics"] == []
    assert {row["status"] for row in as_json(exports, "reference_prices")["data"]} == {"insufficient_data"}


def test_old_statistics_are_not_published_as_current(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=60)
    exports = build(harness, contracts, catalog)
    assert exports["market_overview"].status is Availability.INSUFFICIENT_DATA
    assert exports["reference_prices"].status is Availability.INSUFFICIENT_DATA
    assert exports["data_freshness"].status is Availability.STALE


def test_the_history_keeps_changes_and_never_claims_an_index_too_early(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    source = harness.fixtures / "mywatchprices.csv"
    for days, price in ((0, "300"), (1, "300"), (2, "330"), (3, "330"), (4, "330")):
        harness.now = NOW + timedelta(days=days)
        text = source.read_text(encoding="utf-8").replace(
            "diver;300;2026-01-14;2026-01-14;https://example.invalid/s",
            f"diver;{price};2026-01-14;2026-01-14;https://example.invalid/s",
        )
        harness.run(lambda request, text=text: _answer(text) if "mywatchprices" in str(request.url) else None)
    history = as_json(build(harness, contracts, catalog), "price_history")["data"]
    points = [(point["observed_on"], point["amount"]) for point in history["references"][0]["points"]]
    assert points == [("2026-01-15", 300.0), ("2026-01-17", 330.0), ("2026-01-19", 330.0)]
    series = next(row for row in history["series"] if row["source_id"] == "mywatchprices" and row["brand"] is None)
    assert (len(series["points"]), series["status"]) == (5, "partial")
    index = next(row for row in history["constant_indexes"] if row["source_id"] == "mywatchprices")
    assert (index["status"], index["points"]) == ("insufficient_data", [])
    assert index["reasons"]
    assert not [row for row in history["constant_indexes"] if row["source_id"] == "mostexpensivewatches"]


def _answer(text: str):  # type: ignore[no-untyped-def]
    import httpx

    return httpx.Response(200, text=text)


def test_the_comparison_only_holds_new_watches_of_the_same_reference(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog
) -> None:
    harness.run()
    export = as_json(build(harness, contracts, catalog), "price_comparison")
    # TA-100 was also sold at auction: that price stays out. TA-400 has two prices at the retailer: refused.
    assert [(row["reference"], row["gap_eur"], row["gap_ratio"]) for row in export["data"]["references"]] == [
        ("TA-100", -10.1, -0.101),
        ("TA-300", -1.0, -0.0033),
    ]
    first, second = export["data"]["references"][0]["prices"]
    assert (first["price_type"], second["price_type"]) == ("retail_list", "retail_offer")
    assert export["data"]["pairs"][0]["median_gap_ratio"] is None  # two references: under the threshold
    assert export["status"] == "insufficient_data"
    assert "décote" in export["warning"]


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
        # A text that a spreadsheet would run, in a column that comes from a source.
        listing = session.scalars(select(ListingRow).where(ListingRow.collection == "Alpha")).first()
        assert listing is not None
        session.execute(update(ListingRow).values(url="javascript:alert(1)").where(ListingRow.watch_id.is_not(None)))
        session.execute(
            update(PriceStatisticRow).values(scope_key="=1+1|Alpha").where(PriceStatisticRow.scope_key == "Testora")
        )
        session.commit()
    with Session(harness.engine) as session:
        checksums = write_exports(session, build(harness, contracts, catalog), directory, harness.now)
        publication = session.scalars(select(PublicationRow)).one()
        assert (publication.files, publication.data_as_of) == (checksums, NOW.date())
    assert {path.name for path in directory.iterdir()} == set(checksums)
    overview = json.loads((directory / "market_overview.json").read_text(encoding="utf-8"))
    assert overview["data"]["statistics"][0]["status"] == "insufficient_data"
    with (directory / "reference_prices.csv").open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert (rows[0]["watch_id"], rows[0]["price_eur"], rows[-1]["price_eur"]) == ("seiko-srpd55", "300.0", "")
    assert rows[0]["url"] == ""  # only a web address may become a link
    with (directory / "brands_summary.csv").open(encoding="utf-8", newline="") as stream:
        brands = {(row["source_id"], row["level"], row["brand"]): row for row in csv.DictReader(stream)}
    assert brands["mywatchprices", "brand", "'=1+1|Alpha"]["median_eur"] == "300.0"
    assert brands["mywatchprices", "brand", "Seiko"]["median_eur"] == ""


# --- Schemas, as a frontend uses them


def test_the_published_schemas_describe_the_current_models() -> None:
    stored = {path.name: path.read_text(encoding="utf-8") for path in SCHEMAS.glob("*.schema.json")}
    assert stored == json_schemas(), "run: uv run cadran export-schemas"


@pytest.mark.parametrize("name", NAMES)
def test_the_files_written_today_follow_the_published_schema(
    harness: Harness, contracts: ContractRegistry, catalog: Catalog, name: str
) -> None:
    harness.run()
    schema = json.loads((SCHEMAS / f"{name}.schema.json").read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    assert list(validator.iter_errors(as_json(build(harness, contracts, catalog), name))) == []


EXAMPLES = sorted(SCHEMAS.parent.glob("*/*.example.json"))


@pytest.mark.parametrize("path", EXAMPLES, ids=lambda path: f"{path.parent.name}-{path.name.partition('.')[0]}")
def test_a_file_published_earlier_stays_readable(path: Path) -> None:
    """The examples are frozen: a field removed, renamed or made mandatory since would make this fail."""
    model = {model.model_fields["name"].default: model for model in EXPORTS}[path.name.partition(".")[0]]
    example = model.model_validate_json(path.read_text(encoding="utf-8"))
    assert example.schema_version == path.parent.name
    assert example.data_origin is DataOrigin.SYNTHETIC
    assert example.schema_version.split(".")[0] == SCHEMA_VERSION.split(".")[0]
