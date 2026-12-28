"""How to read the export of one supplier, without writing code for it.

``partner-<name>.feed.json`` sits next to the export. It says where each field is, never what may be done
with it: the rights are in the contract, and only there.
"""

from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from cadran.collectors.base import MalformedResponseError
from cadran.models import PriceType, RawListing
from cadran.normalization.attributes import ConditionGrade

SUFFIX = ".feed.json"
FIELDS = frozenset(RawListing.model_fields) - {"condition_hint"}


class FeedConfig(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    format: Literal["csv", "json", "xml"]
    encoding: str = "utf-8-sig"
    delimiter: str = Field(default=",", min_length=1, max_length=1)
    records: str = ""
    """Path of the records: ``catalog/item`` in XML, ``data/listings`` in JSON. Empty for a plain list."""
    fields: dict[str, str] = Field(min_length=1)
    """CADRAN field, then column or path in the record. ``@id`` reads an XML attribute."""
    constants: dict[str, str] = {}
    """Same value for every record, for example the currency when the export does not repeat it."""
    conditions: dict[str, ConditionGrade] = {}
    """Condition scale of the supplier, in its own words."""
    true_values: tuple[str, ...] = ("1", "true", "yes", "oui", "x")
    false_values: tuple[str, ...] = ("0", "false", "no", "non")
    max_age_days: int = Field(default=7, gt=0)
    """Beyond, the file no longer describes the stock: it is refused rather than dated of today."""

    @model_validator(mode="after")
    def _known_fields(self) -> Self:
        unknown = sorted((set(self.fields) | set(self.constants)) - FIELDS)
        if unknown:
            raise ValueError(f"unknown fields: {', '.join(unknown)}")
        missing = sorted({"external_id", "title"} - set(self.fields))
        if missing:
            raise ValueError(f"fields without a column: {', '.join(missing)}")
        if "price_type" in self.fields:
            raise ValueError("price_type is a constant: a supplier states one nature for its whole export")
        if "price_type" in self.constants:
            PriceType(self.constants["price_type"])
        return self


def load_config(inbox: Path, source_id: str) -> FeedConfig | None:
    path = inbox / f"{source_id}{SUFFIX}"
    if not path.exists():
        return None
    try:
        return FeedConfig.model_validate_json(path.read_text(encoding="utf-8"))
    except (OSError, ValidationError) as error:
        details = error.errors()[0]["msg"] if isinstance(error, ValidationError) else type(error).__name__
        raise MalformedResponseError(f"{path.name}: {details}") from error
