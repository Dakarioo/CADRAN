import json
from pathlib import Path

import pytest

from cadran.cli import main


@pytest.fixture
def workspace(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Real commands on a private and empty workspace. No command of this file uses the network."""
    monkeypatch.setenv("CADRAN_DATABASE_URL", f"sqlite:///{(tmp_path / 'real.db').as_posix()}")
    for name in ("runs", "exports", "backups"):
        monkeypatch.setenv(f"CADRAN_{name.upper()}_DIR", str(tmp_path / name))
    return tmp_path


def test_database_commands(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["db", "current"]) == 3
    assert main(["db", "upgrade"]) == 0
    assert main(["db", "current"]) == 0
    assert main(["db", "downgrade", "0001"]) == 1  # nothing without a confirmation
    assert "Rien n'a été modifié" in capsys.readouterr().err
    assert main(["db", "current"]) == 0
    assert main(["db", "downgrade", "0001", "--yes"]) == 0
    assert main(["db", "current"]) == 3


def test_export_and_status_before_any_collection(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["export"]) == 0
    overview = json.loads((workspace / "exports" / "market_overview.json").read_text(encoding="utf-8"))
    assert (overview["status"], overview["data"]["statistics"], overview["data_origin"]) == (
        "insufficient_data",
        [],
        "real",
    )
    summary = workspace / "summary.md"
    assert main(["status", "--summary", str(summary)]) == 0
    assert "| ebay | waiting_for_permission |" in summary.read_text(encoding="utf-8")
    assert json.loads((workspace / "runs" / "status.json").read_text(encoding="utf-8"))["state"] == "degraded"
    assert main(["stats"]) == 0
    assert "Aucune statistique" in capsys.readouterr().out


def test_backup_commands(workspace: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["backup", "create"]) == 1  # empty database
    assert main(["db", "upgrade"]) == 0
    assert main(["backup", "create"]) == 0
    path = next((workspace / "backups").glob("*.sqlite"))
    assert main(["backup", "verify", str(path)]) == 0
    monkeypatch.setenv("RESTORE_TARGET", f"sqlite:///{(workspace / 'restored.db').as_posix()}")
    assert main(["backup", "restore", str(path), "--to", "$RESTORE_TARGET"]) == 0
    assert (workspace / "restored.db").exists()
    assert main(["backup", "restore", str(path), "--to", "$MISSING"]) == 1
    assert main(["backup", "prune"]) == 0
    assert "0 sauvegardes" in capsys.readouterr().out


def test_erasing_commands(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["freshness"]) == 3  # no rate stored
    assert main(["purge-source", "ebay"]) == 1
    assert "--yes" in capsys.readouterr().err
    assert main(["purge-source", "unknown", "--yes"]) == 1
    assert main(["purge-source", "ebay", "--yes"]) == 0
    entries = (workspace / "backups" / "deletions.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(entry)["source_id"] for entry in entries] == ["ebay"]
    assert main(["forget", "ebay", "missing"]) == 1


def test_evaluation_commands(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sample", str(workspace / "sample.csv")]) == 1
    assert "Aucune annonce à annoter" in capsys.readouterr().out
    assert main(["evaluate", "--product-sheets", "mywatchprices"]) == 1  # nothing collected
    annotations = workspace / "annotations.csv"
    annotations.write_text(
        "title,category,expected_kind,expected_watch_id\nMontre Seiko SRPD55,,watch,seiko-srpd55\n", encoding="utf-8"
    )
    output = workspace / "result.json"
    assert main(["evaluate", "--annotations", str(annotations), "--json", str(output)]) == 0
    assert json.loads(output.read_text(encoding="utf-8"))["annotations"]["overall"]["recall"] == 1.0


def test_sources_command(workspace: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sources"]) == 0
    lines = {line.split()[0]: line for line in capsys.readouterr().out.splitlines()}
    assert lines["ebay"].endswith("aucun")
    assert "publish_aggregates" in lines["mywatchprices"]
    assert main(["backfill", "ebay"]) == 1
