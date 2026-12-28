"""Runtime configuration, read from environment variables and an optional ``.env`` file."""

from enum import StrEnum
from pathlib import Path
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]

# Sources that have a connector. Whether one may run is decided by its contract.
CONNECTORS = ("ecb", "wikidata", "mywatchprices", "galerie_des_montres", "ebay", "partner_feed")


class Mode(StrEnum):
    LOCAL = "local"
    CI = "ci"


class Settings(BaseSettings):
    # An undefined GitHub secret reaches the job as an empty string: it counts as missing.
    model_config = SettingsConfigDict(env_prefix="CADRAN_", env_file=".env", env_ignore_empty=True, extra="ignore")

    mode: Mode = Mode.LOCAL
    log_level: str = "INFO"
    database_url: str = f"sqlite:///{(PROJECT_ROOT / 'data' / 'cadran.db').as_posix()}"
    contracts_dir: Path = PROJECT_ROOT / "data" / "contracts"
    catalog_path: Path = PROJECT_ROOT / "data" / "catalog" / "watches.json"
    enrichment_dir: Path = PROJECT_ROOT / "data" / "catalog" / "enrichment"
    inbox_dir: Path = PROJECT_ROOT / "data" / "inbox"
    runs_dir: Path = PROJECT_ROOT / "reports" / "runs"
    exports_dir: Path = PROJECT_ROOT / "data" / "exports" / "public"
    backups_dir: Path = PROJECT_ROOT / "data" / "backups"

    sources: Annotated[tuple[str, ...], NoDecode] = CONNECTORS

    # Generic on purpose. Set CADRAN_USER_AGENT to name the project and a contact address.
    user_agent: str = "open-data-collector/0.2 (python-httpx)"
    http_timeout_s: float = Field(default=20.0, gt=0)
    http_max_retries: int = Field(default=3, ge=0, le=6)
    http_min_interval_s: float = Field(default=1.0, ge=0)

    fx_max_age_days: int = Field(default=5, ge=0)
    listings_max_age_hours: int = Field(default=36, gt=0)
    price_jump_ratio: float = Field(default=0.4, gt=0)
    max_unmatched_ratio: float = Field(default=0.5, ge=0, le=1)
    min_batch_ratio: float = Field(default=0.5, ge=0, le=1)
    """Below this share of the previous volume, a collection is suspect and nobody is marked missing."""

    stats_min_listings: int = Field(default=5, ge=2)
    stats_window_days: int = Field(default=45, gt=0)
    stats_transaction_window_days: int = Field(default=365, gt=0)
    alert_after_failures: int = Field(default=3, gt=0)

    backup_retention_days: int = Field(default=30, gt=0)
    pg_bin_dir: Path | None = None

    ebay_client_id: SecretStr | None = None
    ebay_client_secret: SecretStr | None = None
    ebay_environment: Literal["production", "sandbox"] = "production"
    ebay_marketplace: str = "EBAY_FR"
    ebay_usage_approved: bool = False
    ebay_max_calls: int = Field(default=200, gt=0)
    ebay_max_pages: int = Field(default=2, gt=0)

    @field_validator("sources", mode="before")
    @classmethod
    def _split_sources(cls, value: object) -> object:
        if isinstance(value, str):
            return tuple(part.strip() for part in value.split(",") if part.strip())
        return value

    @field_validator("sources")
    @classmethod
    def _known_sources(cls, value: tuple[str, ...]) -> tuple[str, ...]:
        unknown = sorted(set(value) - set(CONNECTORS))
        if unknown:
            raise ValueError(f"unknown sources: {', '.join(unknown)}")
        return value
