import json
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from cadran.config.settings import CONNECTORS, PROJECT_ROOT
from cadran.contracts.models import Permission, PermissionStatus, SourceContract
from cadran.contracts.policy import ForbiddenUseError, Use, expires_soon, is_allowed, refusal, require
from cadran.contracts.registry import ContractError, ContractRegistry, load_contracts

TODAY = date(2026, 12, 28)
REAL_CONTRACTS = PROJECT_ROOT / "data" / "contracts"


@pytest.fixture(scope="module")
def real() -> ContractRegistry:
    return load_contracts(REAL_CONTRACTS)


def altered(contract: SourceContract, **changes: object) -> SourceContract:
    return SourceContract.model_validate(contract.model_dump() | changes)


def test_the_contracts_in_force(real: ContractRegistry) -> None:
    allowed = {code for code, contract in real.items() if is_allowed(contract, Use.COLLECT, TODAY)}
    assert allowed == {
        "ecb",
        "wikidata",
        "mywatchprices",
        "galerie_des_montres",
        "mostexpensivewatches",
        "timepiecehunter",
    }
    assert set(CONNECTORS) - {"partner_feed"} <= set(real)
    for contract in real.values():
        assert all(evidence.method != "synthetic" for evidence in contract.permission_evidence)


def test_an_open_licence_is_not_enough_when_the_rights_behind_it_are_unknown(real: ContractRegistry) -> None:
    """Mazalgo licenses medians drawn from a platform that forbids their extraction."""
    contract = real["mazalgo"]
    assert "CC BY 4.0" in contract.license
    assert not any(is_allowed(contract, use, TODAY) for use in Use)
    assert "mazalgo" not in CONNECTORS


def test_ebay_stays_closed_for_every_use(real: ContractRegistry) -> None:
    contract = real["ebay"]
    assert not any(is_allowed(contract, use, TODAY) for use in Use)
    assert contract.retention_days == 1
    assert contract.price_modeling_allowed is Permission.DENIED
    assert contract.redistribution_allowed is Permission.DENIED


@pytest.mark.parametrize(
    ("use", "permission"),
    [
        (Use.COLLECT, "storage_allowed"),
        (Use.ANALYSE, "historical_analysis_allowed"),
        (Use.ANALYSE, "price_modeling_allowed"),
        (Use.PUBLISH_AGGREGATES, "public_aggregation_allowed"),
        (Use.PUBLISH_AGGREGATES, "price_modeling_allowed"),
        (Use.PUBLISH_RECORDS, "public_display_allowed"),
        (Use.REDISTRIBUTE, "redistribution_allowed"),
    ],
)
@pytest.mark.parametrize("value", ["unknown", "denied"])
def test_an_unknown_permission_counts_as_refused(real: ContractRegistry, use: Use, permission: str, value: str) -> None:
    changes: dict[str, object] = {permission: value}
    if permission == "public_display_allowed":
        changes["redistribution_allowed"] = value
    contract = altered(real["mywatchprices"], **changes)
    assert refusal(contract, use, TODAY) == f"{permission} is {value}"
    with pytest.raises(ForbiddenUseError, match=permission):
        require(contract, use, TODAY)


def test_what_may_not_be_stored_may_not_be_used_at_all(real: ContractRegistry) -> None:
    contract = altered(real["mywatchprices"], storage_allowed="denied")
    assert not any(is_allowed(contract, use, TODAY) for use in Use)


def test_an_expired_contract_authorises_nothing(real: ContractRegistry) -> None:
    contract = altered(real["mywatchprices"], expires_at="2026-12-28")
    assert is_allowed(contract, Use.COLLECT, TODAY)
    assert expires_soon(contract, TODAY)
    assert refusal(contract, Use.COLLECT, date(2026, 12, 29)) == "contract expired on 2026-12-28"
    assert not expires_soon(real["mywatchprices"], TODAY)


@pytest.mark.parametrize("status", [status for status in PermissionStatus if status is not PermissionStatus.GRANTED])
def test_only_a_granted_permission_opens_a_source(real: ContractRegistry, status: PermissionStatus) -> None:
    contract = altered(real["mywatchprices"], permission_status=status, storage_allowed="unknown")
    assert refusal(contract, Use.COLLECT, TODAY) == f"permission {status.value}"


@pytest.mark.parametrize(
    ("changes", "message"),
    [
        ({"permission_evidence": []}, "needs evidence"),
        ({"permission_status": "pending"}, "before the permission is granted"),
        ({"public_display_allowed": "denied"}, "implies public display"),
        ({"retention_days": -1}, "greater than or equal to 0"),
        ({"unknown_term": True}, "Extra inputs"),
    ],
)
def test_an_inconsistent_contract_is_refused(real: ContractRegistry, changes: dict, message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        altered(real["mywatchprices"], **changes)


def test_any_change_of_terms_changes_the_version(real: ContractRegistry) -> None:
    contract = real["mywatchprices"]
    assert altered(contract).content_hash == contract.content_hash
    assert altered(contract, retention_days=30).content_hash != contract.content_hash


def test_the_registry_refuses_missing_and_misnamed_files(tmp_path: Path) -> None:
    with pytest.raises(ContractError, match="no contract"):
        load_contracts(tmp_path)
    content = json.loads((REAL_CONTRACTS / "ecb.json").read_text(encoding="utf-8"))
    (tmp_path / "other.json").write_text(json.dumps(content), encoding="utf-8")
    with pytest.raises(ContractError, match="source_id is ecb"):
        load_contracts(tmp_path)
    (tmp_path / "other.json").write_text(json.dumps({**content, "license": ""}), encoding="utf-8")
    with pytest.raises(ContractError, match="license"):
        load_contracts(tmp_path)
