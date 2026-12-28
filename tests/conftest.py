"""Shared fixtures. Every price, rate and listing used by the tests is synthetic."""

import shutil
from datetime import UTC, datetime
from pathlib import Path

import httpx
import pytest

from cadran.catalog.models import Catalog, load_catalog
from cadran.collectors.base import HttpFetcher
from cadran.config.settings import PROJECT_ROOT, Settings
from cadran.contracts.registry import ContractRegistry, load_contracts
from cadran.matching.matcher import CatalogMatcher
from cadran.pipelines.fixtures import fixture_settings

FIXTURES = PROJECT_ROOT / "tests" / "fixtures"
NOW = datetime(2026, 1, 15, 5, 15, tzinfo=UTC)


@pytest.fixture(autouse=True)
def _isolated_environment(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """Neither the developer's variables nor a local .env file may influence a test."""
    import os

    for name in list(os.environ):
        if name.startswith("CADRAN_"):
            monkeypatch.delenv(name)
    monkeypatch.chdir(tmp_path)


@pytest.fixture(scope="session")
def catalog() -> Catalog:
    return load_catalog(PROJECT_ROOT / "data" / "catalog" / "watches.json")


@pytest.fixture(scope="session")
def matcher(catalog: Catalog) -> CatalogMatcher:
    return CatalogMatcher(catalog.watches)


@pytest.fixture(scope="session")
def contracts() -> ContractRegistry:
    """Synthetic contracts: they only authorise the invented data of the tests."""
    return load_contracts(FIXTURES / "contracts")


@pytest.fixture
def fixture_dir(tmp_path: Path) -> Path:
    """A private copy, so that a test may alter an answer."""
    return Path(shutil.copytree(FIXTURES, tmp_path / "fixtures"))


@pytest.fixture
def settings(fixture_dir: Path, tmp_path: Path) -> Settings:
    return fixture_settings(Settings(), fixture_dir, tmp_path / "output")


class Fetchers:
    """Build fetchers over a scripted transport and record the pauses they ask for."""

    def __init__(self) -> None:
        self.pauses: list[float] = []
        self.requests: list[httpx.Request] = []

    def __call__(self, *answers: httpx.Response | Exception, **options: object) -> HttpFetcher:
        script = list(answers)

        def answer(request: httpx.Request) -> httpx.Response:
            self.requests.append(request)
            step = script.pop(0) if len(script) > 1 else script[0]
            if isinstance(step, Exception):
                raise step
            return step

        client = httpx.Client(transport=httpx.MockTransport(answer))
        options = {"max_retries": 2, "min_interval_s": 0.0, **options}
        return HttpFetcher(client, sleep=self.pauses.append, **options)  # type: ignore[arg-type]


@pytest.fixture
def fetchers() -> Fetchers:
    return Fetchers()
