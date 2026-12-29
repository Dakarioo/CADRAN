"""Properties of the workflows that a syntax check does not see."""

import re
from datetime import UTC, datetime
from zoneinfo import ZoneInfo

import pytest

from cadran.config.settings import PROJECT_ROOT
from cadran.contracts.registry import load_contracts
from cadran.pipelines.daily import STEPS

WORKFLOWS = PROJECT_ROOT / ".github" / "workflows"
CONTRACTS = PROJECT_ROOT / "data" / "contracts"
DAILY = (WORKFLOWS / "daily.yml").read_text(encoding="utf-8")
PAGES = (WORKFLOWS / "pages.yml").read_text(encoding="utf-8")
PREPARE_DATA = (WORKFLOWS.parents[1] / "web/scripts/prepare-data.mjs").read_text(encoding="utf-8")


def step(name: str) -> str:
    """Text of one step, up to the next one."""
    return re.split(r"\n      (?:- |# )", DAILY.split(f"- name: {name}\n", 1)[1])[0]


def test_the_schedule_is_a_quarter_past_six_in_paris_all_year() -> None:
    assert re.findall(r'cron: "([^"]+)"\n\s+timezone: "([^"]+)"', DAILY) == [("15 6 * * *", "Europe/Paris")]
    paris = ZoneInfo("Europe/Paris")
    departures = [datetime(2027, month, 1, 6, 15, tzinfo=paris).astimezone(UTC).hour for month in (1, 7)]
    assert departures == [5, 4]  # a fixed UTC time would drift by one hour in summer


def test_a_dropped_start_is_caught_up_the_same_day() -> None:
    # 29 December 2026: the first scheduled start never came. The second one does not depend on the time zone field.
    first, second = re.findall(r'cron: "(\d+) (\d+) \* \* \*"', DAILY)
    assert first == ("15", "6")
    assert 4 <= int(second[1]) - 5 < 12
    assert second[0] != "0"  # GitHub is busiest at the start of every hour


def test_every_manual_choice_is_a_real_step() -> None:
    choices = re.findall(r"^          - (\S+)$", DAILY.split("options:", 1)[1].split("default:", 1)[0], re.MULTILINE)
    archives = {f"archive:{code}" for code, contract in load_contracts(CONTRACTS).items() if contract.archives}
    assert set(choices) - {"toutes"} <= {*STEPS, *archives}
    assert archives <= set(choices)
    assert {name for name in STEPS if ":" in name} <= set(choices)


def test_runs_never_overlap_and_always_end() -> None:
    assert "cancel-in-progress: false" in DAILY
    assert re.search(r"timeout-minutes: \d+", DAILY)


@pytest.mark.parametrize("name", ["ci.yml", "daily.yml", "surveillance.yml"])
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


def job(name: str) -> str:
    """Text of one job of the publication, up to the next one."""
    return re.split(r"\n  (?=\w)", PAGES.split(f"\n  {name}:\n", 1)[1])[0]


def test_only_the_deployment_can_publish_and_it_runs_no_code_of_the_repository() -> None:
    assert re.findall(r"^ +([\w-]+): write$", PAGES, re.MULTILINE) == ["pages", "id-token"]
    assert re.findall(r"^ +([\w-]+): write$", job("deploy"), re.MULTILINE) == ["pages", "id-token"]
    assert "run:" not in job("deploy")
    assert "actions/checkout" not in job("deploy")
    assert "git push" not in PAGES
    assert "secrets." not in PAGES
    assert all(re.search(r"@[0-9a-f]{40} # v", line) for line in PAGES.splitlines() if "uses:" in line)


def test_a_failed_collection_publishes_nothing() -> None:
    name = re.findall(r"^name: (.+)$", DAILY, re.MULTILINE)[0]
    assert f'workflows: ["{name}"]' in PAGES
    # A cancelled run is ignored. After a failure, prepare-data refuses the files unless every price and rate was read.
    assert 'contains(fromJSON(\'["success", "failure"]\'), github.event.workflow_run.conclusion)' in job("build")
    assert "failedSources(documents.pipeline_status)" in PREPARE_DATA
    assert "github.event.workflow_run.head_repository.full_name == github.repository" in job("build")
    assert "github.event_name == 'workflow_run' && '--require=daily_run'" in job("build")
    # The site never collects by itself, and reads what the daily run left under this name.
    assert "cadran run" not in PAGES
    assert "rapport-${{ github.run_id }}-${{ github.run_attempt }}" in DAILY
    assert "rapport-$id-$attempt" in job("build")


@pytest.mark.parametrize("name", ["ci.yml", "pages.yml"])
def test_a_slow_download_cannot_block_the_site(name: str) -> None:
    # 28 December 2026: a slow mirror kept the installation of unused fonts busy for a quarter of an hour.
    text = (WORKFLOWS / name).read_text(encoding="utf-8")
    assert "--with-deps" not in text
    assert "timeout 90 npx playwright install" in text


def test_the_site_is_tested_before_and_checked_after_its_publication() -> None:
    order = [job("build").index(text) for text in ("prepare-data", "npm test", "run build", "test:e2e", "upload-pages")]
    assert order == sorted(order)
    assert "needs: build" in job("deploy")
    assert "needs: [build, deploy]" in job("verify")
    assert "cancel-in-progress: false" in PAGES


def test_a_change_of_contract_is_applied_without_any_collection() -> None:
    trigger = DAILY.split("\non:\n", 1)[1].split("\n  schedule:", 1)[0]
    assert re.findall(r'- "([^"]+)"', trigger) == ["data/contracts/**"]
    assert 'if [[ "$GITHUB_EVENT_NAME" == "push" ]]; then only=(--only retention analytics); fi' in step("Pipeline")
    # The suspension of the schedule never keeps a withdrawn source online.
    assert "github.event_name != 'schedule' || vars.CADRAN_SCHEDULE != 'false'" in DAILY
    # A source out of order does not prevent the publication, in this case only.
    assert "github.event.workflow_run.event == 'push' && '--allow-failed-sources'" in job("build")
    # Built at once, the site would find no set of files without the withdrawn source.
    assert "data/contracts" not in PAGES


def test_the_assessment_reads_and_never_changes_anything() -> None:
    text = (WORKFLOWS / "surveillance.yml").read_text(encoding="utf-8")
    assert "cadran watch" in text
    assert "secrets." not in text
    assert "cadran run" not in text
    assert "update" not in re.sub(r"updatedAt", "", text.split("dependances:", 1)[1])
    # Three hours after the collection: late enough for a delayed start, early enough for the same morning.
    assert re.findall(r'cron: "([^"]+)"\n\s+timezone: "([^"]+)"', text) == [("30 9 * * *", "Europe/Paris")]
