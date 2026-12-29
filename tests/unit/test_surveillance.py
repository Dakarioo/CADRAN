"""What the daily assessment says, on invented runs and an invented site."""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

import httpx
import pytest

from cadran import commands
from cadran.cli import main
from cadran.contracts.models import SourceContract
from cadran.contracts.registry import ContractRegistry
from cadran.monitoring.surveillance import Assessment, Execution, Level, Site, assess, to_markdown
from cadran.pipelines.results import RunReport, StepResult

NOW = datetime(2027, 3, 10, 8, 30, tzinfo=UTC)
CREATED = datetime(2026, 12, 28, 15, 17, tzinfo=UTC)


def run(hours_ago: float, conclusion: str = "success", event: str = "schedule") -> Execution:
    start = NOW - timedelta(hours=hours_ago)
    return Execution(
        id=int(hours_ago * 10),
        event=event,
        status="completed",
        conclusion=conclusion,
        created_at=start,
        updated_at=start + timedelta(minutes=2),
    )


def site(**change: Any) -> Site:
    source = {"source_id": "s", "state": "healthy", "reasons": [], "consecutive_failures": 0, "valid_prices": 1200}
    content: dict[str, Any] = {
        "manifest": {
            "data_as_of": "2027-03-10",
            "generated_at": "2027-03-10T05:20:00Z",
            "published_at": "2027-03-10T05:25:00Z",
        },
        "pipeline_status": {
            "persistence": {"kind": "temporary_relay", "run_days": 12, "observation_days": 12},
            "sources": [source | change.pop("source", {})],
        },
        "data_freshness": [{"source_id": "s", "status": "available", "last_day": "2027-03-10"}],
    }
    return Site(**(content | change))


def judge(
    contracts: ContractRegistry | None = None,
    daily: tuple[Execution, ...] = (run(3.3), run(27.3)),
    publications: tuple[Execution, ...] = (run(3.2, event="workflow_run"),),
    online: Site | None = None,
    **options: Any,
) -> Assessment:
    return assess(
        daily=daily,
        publications=publications,
        site=online or site(),
        contracts=contracts or {},
        now=NOW,
        scheduled_since=options.pop("scheduled_since", CREATED),
        **options,
    )


def test_an_ordinary_day_raises_nothing() -> None:
    result = judge()
    assert result.findings == ()
    text = to_markdown(result)
    assert "État : normal" in text
    assert "| Déclenchement | planifié |" in text
    assert "| Prix valides en ligne | 1 200 |" in text
    assert "| Durée | 2 min 00 s |" in text


def test_the_medians_of_a_publisher_are_not_counted_as_prices_of_watches() -> None:
    online = site()
    online.manifest["second_hand"] = {"source_id": "m"}
    online.pipeline_status["sources"].append(
        {"source_id": "m", "state": "healthy", "reasons": [], "consecutive_failures": 0, "valid_prices": 2021}
    )
    steps = tuple(
        StepResult(name=name, status="success", duration_s=1, metrics={"new_observations": count, "rejected": 1})
        for name, count in (("listings:s", 1200), ("aggregates:m", 2021))
    )
    report = RunReport.model_construct(steps=steps)
    text = to_markdown(judge(online=online, last_report=report))
    assert "| Prix valides en ligne | 1 200 |" in text
    assert "| Médianes d'éditeur en ligne | 2 021 |" in text
    assert "| Nouvelles observations | 1 200 |" in text
    assert "| Nouvelles médianes d'éditeur | 2 021 |" in text
    assert "| Lignes rejetées | 2 |" in text


@pytest.mark.parametrize(
    ("daily", "level"),
    [
        ((run(3, "failure"), run(27)), Level.WARNING),
        ((run(3, "failure"), run(27, "failure"), run(51)), Level.ALERT),
        ((run(3, "timed_out"), run(27, "failure"), run(51)), Level.ALERT),
    ],
)
def test_two_failures_in_a_row_are_an_alert(daily: tuple[Execution, ...], level: Level) -> None:
    assert [finding.level for finding in judge(daily=daily).findings] == [level]


def test_a_manual_success_does_not_hide_a_missing_schedule() -> None:
    result = judge(daily=(run(3.3, event="workflow_dispatch"), run(50)))
    assert len(result.alerts) == 1
    assert "aucune exécution depuis plus de 26 heures" in result.alerts[0].text
    assert "Déclenchement | manuel" in to_markdown(result)


def test_the_first_day_of_a_schedule_is_not_a_failure() -> None:
    manual = (run(3.3, event="workflow_dispatch"),)
    young = judge(daily=manual, scheduled_since=NOW - timedelta(hours=16))
    assert young.findings == ()
    assert "| Dernière exécution planifiée | aucune à ce jour |" in to_markdown(young)
    assert "aucune n'a encore eu lieu" in judge(daily=manual).alerts[0].text
    suspended = judge(daily=manual, is_suspended=True)
    assert [finding.level for finding in suspended.findings] == [Level.WARNING]


def test_a_publication_that_failed_or_did_not_follow() -> None:
    failed = judge(publications=(run(3.2, "failure"), run(27, "success")))
    assert ["Publication" in finding.text for finding in failed.alerts] == [True]
    # A skipped publication belongs to a cancelled collection: the previous one counts.
    assert judge(publications=(run(3, "skipped"), run(27))).findings == ()
    old = {"data_as_of": "2027-03-09", "generated_at": "2027-03-09T05:20:00Z", "published_at": "2027-03-09T05:25:00Z"}
    late = judge(online=site(manifest=old))
    assert "n'est pas en ligne" in late.alerts[0].text
    # The collection has just ended: its publication is still being built.
    assert judge(daily=(run(0.2), run(24.2)), online=site(manifest=old)).findings == ()


def test_the_site_is_unreachable_or_old() -> None:
    assert "illisible, ConnectTimeout" in judge(online=Site(error="ConnectTimeout")).alerts[0].text
    old = {"data_as_of": "2027-03-05", "generated_at": "2027-03-10T05:20:00Z", "published_at": "2027-03-10T05:25:00Z"}
    assert "vieux de 5 jours" in judge(online=site(manifest=old)).alerts[0].text
    stale = [{"source_id": "s", "status": "stale", "last_day": "2027-02-01"}]
    assert "donnée périmée" in judge(online=site(data_freshness=stale)).alerts[0].text


def test_a_source_that_drops_or_fails() -> None:
    drop = judge(online=site(source={"state": "degraded", "reasons": ["volume anormalement bas"]}))
    assert [(finding.level, finding.text) for finding in drop.findings] == [
        (Level.ALERT, "s : volume anormalement bas, aucune disparition n'est déduite.")
    ]
    grew = judge(online=site(source={"state": "degraded", "reasons": ["volume anormalement élevé"]}))
    assert [finding.level for finding in grew.findings] == [Level.WARNING]
    failing = judge(online=site(source={"state": "failed", "consecutive_failures": 2, "reasons": ["http_503"]}))
    assert [finding.level for finding in failing.findings] == [Level.ALERT]


def test_the_history_is_lost_when_no_run_carries_it() -> None:
    quiet = judge(daily=(run(24 * 22),), is_suspended=True)
    assert any("disparaît dans 8 jours" in finding.text for finding in quiet.alerts)
    gone = judge(daily=(run(24 * 31),), is_suspended=True)
    assert any("repartirait de zéro" in finding.text for finding in gone.alerts)


def test_a_change_of_contract_that_failed_is_an_alert_until_the_next_success() -> None:
    withdrawal = run(1, "failure", event="push")
    result = judge(daily=(withdrawal, run(3.3), run(27.3)))
    assert ["Contrats" in finding.text for finding in result.alerts] == [True]
    # It collects nothing: it neither counts as the last collection nor as a failed one.
    assert "| Résultat | réussite |" in to_markdown(result)
    assert judge(daily=(run(3.3), run(5, "failure", event="push"), run(27.3))).findings == ()


def test_a_permission_that_ends_or_was_read_long_ago(contracts: ContractRegistry) -> None:
    contract: SourceContract = contracts["mywatchprices"]

    def judged(**change: Any) -> list[tuple[Level, str]]:
        changed = contract.model_copy(update={"permission_evidence": (), **change})
        return [(f.level, f.text) for f in judge({"mywatchprices": changed}).findings]

    assert judged() == []
    assert judged(expires_at=date(2027, 3, 20))[0][0] is Level.WARNING
    assert "expirée" in judged(expires_at=date(2027, 3, 1))[0][1]
    old = contract.permission_evidence[0].model_copy(update={"read_on": date(2026, 8, 1)})
    assert "à relire" in judged(permission_evidence=(old,))[0][1]


def test_the_command_fails_only_when_a_person_must_act(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    now = datetime.now(UTC)
    line = {"databaseId": 1, "event": "schedule", "status": "completed", "conclusion": "success", "url": ""}
    start, end = (now - timedelta(hours=2)).isoformat(), (now - timedelta(minutes=110)).isoformat()
    runs = tmp_path / "runs.json"
    runs.write_text(json.dumps([line | {"createdAt": start, "updatedAt": end}]), encoding="utf-8")
    content = site().model_dump()
    content["manifest"] |= {"data_as_of": f"{now:%Y-%m-%d}", "generated_at": end}
    files = {
        "manifest": content["manifest"],
        "exports/pipeline_status": {"data": content["pipeline_status"]},
        "exports/data_freshness": {"data": content["data_freshness"]},
    }
    status = 200

    def answer(request: httpx.Request) -> httpx.Response:
        name = request.url.path.removeprefix("/CADRAN/data/").removesuffix(".json")
        return httpx.Response(status, json=files[name])

    client = httpx.Client
    monkeypatch.setattr(commands.httpx, "Client", lambda **_: client(transport=httpx.MockTransport(answer)))
    summary = tmp_path / "summary.md"
    arguments = ["watch", "--runs", str(runs), "--publications", str(runs), "--site", "https://example.org/CADRAN/"]
    arguments += ["--scheduled-since", "2026-12-28T16:17:28.000+01:00", "--summary", str(summary)]
    assert main(arguments) == 0
    assert "# Bilan quotidien" in summary.read_text(encoding="utf-8")
    status = 503
    assert main(arguments) == 1
    assert "illisible, HTTPStatusError" in capsys.readouterr().out
