"""Contracts read from ``data/contracts``: one JSON file per source, named after it."""

from collections.abc import Iterator, Mapping
from pathlib import Path

from pydantic import ValidationError

from cadran.contracts.models import SourceContract

PARTNER_PREFIX = "partner-"


class ContractError(Exception):
    """A contract is missing or invalid: the source must not be used."""


class ContractRegistry(Mapping[str, SourceContract]):
    def __init__(self, contracts: dict[str, SourceContract]) -> None:
        self._contracts = contracts

    def __getitem__(self, source_id: str) -> SourceContract:
        return self._contracts[source_id]

    def __iter__(self) -> Iterator[str]:
        return iter(self._contracts)

    def __len__(self) -> int:
        return len(self._contracts)

    def __contains__(self, source_id: object) -> bool:
        return source_id in self._contracts

    def including(self, *others: SourceContract) -> "ContractRegistry":
        return ContractRegistry(self._contracts | {contract.source_id: contract for contract in others})


def read_contract(path: Path) -> SourceContract:
    try:
        return SourceContract.model_validate_json(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise ContractError(f"{path.name}: unreadable contract") from error
    except ValidationError as error:
        details = "; ".join(
            f"{'.'.join(map(str, item['loc'])) or 'contract'}: {item['msg']}" for item in error.errors()
        )
        raise ContractError(f"{path.name}: {details}") from error


def load_contracts(directory: Path) -> ContractRegistry:
    contracts: dict[str, SourceContract] = {}
    for path in sorted(directory.glob("*.json")):
        contract = read_contract(path)
        if contract.source_id != path.stem:
            raise ContractError(f"{path.name}: source_id is {contract.source_id}")
        contracts[contract.source_id] = contract
    if not contracts:
        raise ContractError(f"no contract in {directory.name}/")
    return ContractRegistry(contracts)
