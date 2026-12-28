"""Properties of the workflows that a syntax check does not see."""

import re
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from cadran.config.settings import PROJECT_ROOT
from cadran.pipelines.daily import STEPS

WORKFLOWS = PROJECT_ROOT / ".github" / "workflows"
DAILY = (WORKFLOWS / "daily.yml").read_text(encoding="utf-8")


def step(name: str) -> str:
    """Text of one step, up to the next one."""
    return re.split(r"\n      (?:- |# )", DAILY.split(f"- name: {name}\n", 1)[1])[0]


def test_the_schedule_is_a_quarter_past_six_in_paris_all_year() -> None:
    assert re.findall(r'cron: "([^"]+)"\n\s+timezone: "([^"]+)"', DAILY) == [("15 6 * * *", "Europe/Paris")]
    paris = ZoneInfo("Europe/Paris")
    departures = [datetime(2027, month, 1, 6, 15, tzinfo=paris).astimezone(UTC).hour for month in (1, 7)]
    assert departures == [5, 4]  # a fixed UTC time would drift by one hour in summer


def test_every_manual_choice_is_a_real_step() -> None:
    choices = re.findall(r"^          - (\S+)$", DAILY.split("options:", 1)[1].split("default:", 1)[0], re.MULTILINE)
    assert set(choices) - {"toutes"} <= set(STEPS)
    assert {name for name in STEPS if ":" in name} <= set(choices)


def test_runs_never_overlap_and_always_end() -> None:
    assert "cancel-in-progress: false" in DAILY
    assert re.search(r"timeout-minutes: \d+", DAILY)


@pytest.mark.parametrize("name", ["ci.yml", "daily.yml"])
def test_workflows_cannot_write_to_the_repository(name: str) -> None:
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    assert "contents: read" in text
    assert ": write" not in text
    assert "git push" not in text
    # Actions are pinned to a commit: a moved tag cannot change what runs.
    assert all(re.search(r"@[0-9a-f]{40} # v", line) for line in text.splitlines() if "uses:" in line)


def test_a_scheduled_start_is_never_confused_with_a_manual_one() -> None:
    # GitHub names the event itself: "schedule" or "workflow_dispatch".
    assert re.findall(r"^  CADRAN_TRIGGER: (.+)$", DAILY, re.MULTILINE) == ["${{ github.event_name }}"]
    assert "cadran reliability --summary" in step("Fiabilité des collectes")
    assert "!cancelled()" in step("Fiabilité des collectes")  # measured after a failure too


def test_the_database_is_shared_only_after_the_contracts_were_checked() -> None:
    assert "cadran db share-check" in step("Copie de l'état")
    assert "env.CADRAN_DATABASE_URL == ''" in step("Copie de l'état")
    assert "steps.state.outputs.shareable == 'true'" in step("Dépôt de l'état temporaire")
    assert not re.search(r"\.(?:db|sqlite|dump)", step("Rapports et exports publics"))


def test_secrets_are_never_written_in_the_file() -> None:
    names = set(re.findall(r"secrets\.(\w+)", DAILY))
    assert names == {"CADRAN_DATABASE_URL", "CADRAN_EBAY_CLIENT_ID", "CADRAN_EBAY_CLIENT_SECRET"}
    for name in names:
        assert re.findall(rf"^ +{name}: (.+)$", DAILY, re.MULTILINE)[0] == f"${{{{ secrets.{name} }}}}"
