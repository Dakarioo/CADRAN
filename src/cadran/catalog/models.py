"""Verified level of the catalogue.

``data/catalog/watches.json`` only holds facts read on an official source; anything not read is null. What a
program extracted and nobody confirmed lives apart: see ``cadran.catalog.candidates``. Automatic enrichment
lives in ``data/catalog/enrichment/``.
"""

from collections import Counter
from datetime import date
from enum import StrEnum
from pathlib import Path
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, ValidationError, model_validator

from cadran.catalog.brands import watch_identifier
from cadran.normalization.reference import reference_key


class MovementType(StrEnum):
    AUTOMATIC = "automatic"
    MANUAL = "manual"
    QUARTZ = "quartz"
    SOLAR = "solar"


class CaseMaterial(StrEnum):
    STEEL = "steel"
    TITANIUM = "titanium"
    TITANIUM_STEEL = "titanium_steel"
    STEEL_WHITE_GOLD = "steel_white_gold"
    STEEL_YELLOW_GOLD = "steel_yellow_gold"
    STEEL_ROSE_GOLD = "steel_rose_gold"
    STEEL_PLATINUM = "steel_platinum"
    STEEL_CERAMIC = "steel_ceramic"
    YELLOW_GOLD = "yellow_gold"
    WHITE_GOLD = "white_gold"
    ROSE_GOLD = "rose_gold"
    PLATINUM = "platinum"


class VerificationMethod(StrEnum):
    OFFICIAL_PAGE = "official_page"
    """The manufacturer page itself was read."""
    SEARCH_INDEX = "search_index"
    """Read in search engine extracts of the manufacturer page, which refuses automated clients."""


class PublishedNames(BaseModel):
    """Wording of the source, kept next to the normalised values."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    reference: str = Field(min_length=1)
    name: str = Field(min_length=1)
    movement: str | None = None
    case_material: str | None = None


class Watch(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    watch_id: str = Field(pattern=r"^[a-z0-9]+-[a-z0-9]+$")
    brand: str = Field(min_length=1)
    collection: str = Field(min_length=1)
    model: str = Field(min_length=1)
    reference_number: str = Field(min_length=1)
    display_name: str = Field(min_length=1)
    movement_type: MovementType | None
    case_material: CaseMaterial | None
    case_diameter_mm: float | None = Field(gt=10, lt=70)
    water_resistance_m: int | None = Field(gt=0)
    release_year: int | None = Field(ge=1900, le=2100)
    discontinued_year: int | None = Field(ge=1900, le=2100)
    source_url: HttpUrl
    source_verified_at: date
    verification_method: VerificationMethod
    as_published: PublishedNames
    notes: str | None = None

    @property
    def reference_key(self) -> str:
        return reference_key(self.brand, self.reference_number)

    @model_validator(mode="after")
    def _consistent(self) -> Self:
        if self.watch_id != watch_identifier(self.brand, self.reference_key):
            raise ValueError(f"{self.watch_id}: identifier does not match brand and reference")
        if reference_key(self.brand, self.as_published.reference) != self.reference_key:
            raise ValueError(f"{self.watch_id}: published reference differs from reference_number")
        if self.release_year and self.discontinued_year and self.discontinued_year < self.release_year:
            raise ValueError(f"{self.watch_id}: discontinued before release")
        return self


class Catalog(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal[1]
    watches: tuple[Watch, ...] = Field(min_length=1)

    @model_validator(mode="after")
    def _unique(self) -> Self:
        repeated = [key for key, count in Counter(watch.watch_id for watch in self.watches).items() if count > 1]
        if repeated:
            raise ValueError(f"duplicate watch_id: {', '.join(repeated)}")
        return self

    @property
    def brands(self) -> tuple[str, ...]:
        return tuple(dict.fromkeys(watch.brand for watch in self.watches))


class CatalogError(Exception):
    """The catalogue is missing or invalid: nothing can be matched."""


def load_catalog(path: Path) -> Catalog:
    try:
        return Catalog.model_validate_json(path.read_text(encoding="utf-8"))
    except OSError as error:
        raise CatalogError(f"catalogue not readable: {path.name}") from error
    except ValidationError as error:
        raise CatalogError(f"invalid catalogue: {error}") from error
