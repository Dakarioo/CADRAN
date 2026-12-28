import json
import logging

import pytest
from pydantic import ValidationError

from cadran.config.settings import Settings
from cadran.config.sources import POLICIES
from cadran.utils.logging import JsonFormatter


def test_sources_are_read_from_a_comma_separated_variable(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CADRAN_SOURCES", "ecb, wikidata")
    assert Settings().sources == ("ecb", "wikidata")


def test_an_unknown_source_is_refused(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CADRAN_SOURCES", "ecb,chrono24")
    with pytest.raises(ValidationError, match="chrono24"):
        Settings()


def test_an_empty_secret_counts_as_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CADRAN_EBAY_CLIENT_ID", "")
    monkeypatch.setenv("CADRAN_DATABASE_URL", "")
    assert Settings().ebay_client_id is None
    assert Settings().database_url.startswith("sqlite:///")


def test_secrets_are_masked(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CADRAN_EBAY_CLIENT_SECRET", "synthetic-secret")
    assert "synthetic-secret" not in repr(Settings())


def test_ebay_policy_reflects_its_licence() -> None:
    policy = POLICIES["ebay"]
    assert not policy.redistribution_allowed
    assert not policy.price_modeling_allowed
    assert policy.retention_days == 1


def test_json_logs_keep_the_structured_fields() -> None:
    record = logging.LogRecord("cadran", logging.INFO, "f.py", 1, "step", None, None)
    record.step = "fx:ecb"
    payload = json.loads(JsonFormatter().format(record))
    assert (payload["event"], payload["step"], payload["level"]) == ("step", "fx:ecb", "INFO")
