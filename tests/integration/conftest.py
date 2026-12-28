"""The pipeline on synthetic answers, with the possibility to change some of them."""

from collections.abc import Callable, Iterator
from pathlib import Path

import httpx
import pytest

from cadran.config.settings import Settings
from cadran.models import DataOrigin
from cadran.pipelines.daily import DailyPipeline
from cadran.pipelines.fixtures import fixture_transport
from cadran.pipelines.results import RunReport
from cadran.storage.database import open_database
from tests.conftest import NOW

Handler = Callable[[httpx.Request], httpx.Response | None]


class Harness:
    """Run the pipeline on fixtures, with the possibility to replace some answers."""

    def __init__(self, settings: Settings, fixtures: Path) -> None:
        self.settings = settings
        self.fixtures = fixtures
        self.engine = open_database(settings.database_url)
        self.now = NOW

    def pipeline(self, override: Handler | None = None, **changes: object) -> DailyPipeline:
        regular = fixture_transport(self.fixtures)

        def answer(request: httpx.Request) -> httpx.Response:
            replaced = override(request) if override else None
            return replaced or regular.handle_request(request)

        return DailyPipeline(
            self.settings.model_copy(update=changes),
            self.engine,
            httpx.Client(transport=httpx.MockTransport(answer)),
            origin=DataOrigin.SYNTHETIC,
            clock=lambda: self.now,
            sleep=lambda _: None,
        )

    def run(self, override: Handler | None = None, only: tuple[str, ...] | None = None, **changes: object) -> RunReport:
        return self.pipeline(override, **changes).run(only)


@pytest.fixture
def harness(settings: Settings, fixture_dir: Path) -> Iterator[Harness]:
    harness = Harness(settings, fixture_dir)
    yield harness
    harness.engine.dispose()
