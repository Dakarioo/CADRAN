from datetime import timedelta

import httpx
import pytest
from sqlalchemy.orm import Session

from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.monitoring.health import HealthReport, SourceHealth, State, measure_health, to_markdown
from tests.conftest import NOW
from tests.integration.conftest import Handler, Harness


def health(harness: Harness, contracts: ContractRegistry, **changes: object) -> HealthReport:
    with Session(harness.engine) as session:
        return measure_health(session, contracts, harness.settings.model_copy(update=changes), harness.now)


def of(report: HealthReport, source: str) -> SourceHealth:
    return next(item for item in report.sources if item.source_id == source)


def broken(name: str) -> Handler:
    return lambda request: httpx.Response(500) if name in str(request.url) else None


def test_before_any_run_nothing_is_healthy(harness: Harness, contracts: ContractRegistry) -> None:
    report = health(harness, contracts)
    assert {source.state for source in report.sources} == {State.DEGRADED, State.WAITING_FOR_PERMISSION}
    assert of(report, "ecb").reasons == ("jamais exécutée",)
    assert (report.last_run_at, report.last_successful_run_at) == (None, None)


def test_after_a_successful_run(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run()
    report = health(harness, contracts)
    assert {source.source_id: source.state.value for source in report.sources} == {
        "ebay": "healthy",  # open in these tests only, with a synthetic contract
        "ecb": "healthy",
        "galerie_des_montres": "healthy",
        "mywatchprices": "healthy",
        "partner-synthetic": "healthy",
        "watchcharts": "waiting_for_permission",
        "wikidata": "healthy",
    }
    prices = of(report, "mywatchprices")
    assert (prices.fetched, prices.valid_prices, prices.rejected, prices.observations) == (8, 6, 1, 7)
    assert prices.matching_rate == 0.875
    assert report.state is State.HEALTHY
    assert (report.last_run_at, report.last_successful_run_at) == (NOW, NOW)
    assert "| mywatchprices | healthy |" in to_markdown(report)


def test_a_source_without_permission_is_never_healthy(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run()
    closed = contracts.including(
        SourceContract.model_validate(
            contracts["ebay"].model_dump() | {"permission_status": "not_requested", "storage_allowed": "unknown"}
        )
    )
    source = of(health(harness, closed), "ebay")
    assert (source.state, source.reasons) == (State.WAITING_FOR_PERMISSION, ("permission not_requested",))


def test_missing_credentials_and_disabled_sources(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run(ebay_client_id=None)
    assert of(health(harness, contracts), "ebay").state is State.DISABLED
    report = health(harness, contracts, sources=("ecb",))
    assert of(report, "mywatchprices").reasons == ("désactivée par la configuration",)
    assert of(report, "partner-synthetic").state is State.DISABLED


def test_repeated_failures_raise_an_alert(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run()
    expected = [(State.DEGRADED, 1, 0), (State.DEGRADED, 2, 0), (State.FAILED, 3, 1)]
    for state, failures, alerts in expected:
        harness.run(broken("mywatchprices"))
        report = health(harness, contracts)
        source = of(report, "mywatchprices")
        assert (source.state, source.consecutive_failures, len(report.alerts)) == (state, failures, alerts)
        assert source.last_error_code == "source_unavailable"
        assert source.last_success_at == NOW
    assert report.state is State.FAILED
    assert "3 échecs consécutifs" in to_markdown(report)
    harness.run()
    assert of(health(harness, contracts), "mywatchprices").state is State.HEALTHY


def test_a_source_that_never_worked_has_failed(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run(broken("eurofxref"))
    assert of(health(harness, contracts), "ecb").state is State.FAILED


def test_stale_data_is_degraded(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=3)
    report = health(harness, contracts)
    assert of(report, "mywatchprices").reasons == ("données périmées",)
    # Read every thirty days: three days old is not late.
    assert of(report, "galerie_des_montres").state is State.HEALTHY


def test_an_abnormally_small_collection_is_degraded(harness: Harness, contracts: ContractRegistry) -> None:
    harness.run()
    harness.now = NOW + timedelta(days=1)
    lines = (harness.fixtures / "mywatchprices.csv").read_text(encoding="utf-8").splitlines()
    small = httpx.Response(200, text="\n".join(lines[:2]))
    report = harness.run(lambda request: small if "mywatchprices" in str(request.url) else None)
    assert report.issues["collection_shrunk"] == 1
    source = of(health(harness, contracts), "mywatchprices")
    assert (source.state, source.reasons) == (State.DEGRADED, ("volume anormalement bas",))


def test_the_public_form_leaves_alerts_out(harness: Harness, contracts: ContractRegistry) -> None:
    assert "alerts" not in health(harness, contracts).public()


@pytest.mark.parametrize("days", [0, 30])
def test_a_contract_about_to_expire_is_reported(harness: Harness, contracts: ContractRegistry, days: int) -> None:
    harness.run()
    expires = (NOW + timedelta(days=days)).date()
    changed = contracts.including(contracts["ecb"].model_copy(update={"expires_at": expires}))
    assert of(health(harness, changed), "ecb").reasons == (f"le contrat expire le {expires}",)
