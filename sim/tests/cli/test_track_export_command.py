import json
from pathlib import Path

import pytest
from telemetry_cases import EVENT, SyntheticSession, store_session
from typer.testing import CliRunner

from neural_delta.cli.app import ExitCode, app
from neural_delta.telemetry import sources


@pytest.fixture(autouse=True)
def synthetic_event(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sources, "INTERLAGOS_2026", EVENT)


def log_events(text: str) -> dict[str, dict[str, object]]:
    events = [json.loads(line) for line in text.splitlines() if line.startswith("{")]
    return {event["event"]: event for event in events}


@pytest.mark.usefixtures("configured_environment")
def test_export_writes_the_web_file_in_the_repository_and_logs_the_quality(
    data_dir: Path,
    git_repository: Path,
) -> None:
    store_session(data_dir, SyntheticSession())

    result = CliRunner().invoke(app, ["track", "export"])

    assert result.exit_code == 0, result.stderr
    document = json.loads((git_repository / "web" / "public" / "track" / "lap.json").read_bytes())
    assert document["schema_version"] == "1.0.0"
    events = log_events(result.stderr)
    assert {"median_offset", "offset_percentile_95", "outside_fraction"} <= events["lap_aligned"].keys()
    assert events["track_built"]["boundary_crossings"] == 0
    assert "77" not in json.dumps(events["reference_lap_selected"])


@pytest.mark.usefixtures("configured_environment", "git_repository")
def test_export_without_the_data_says_which_command_to_run(tmp_path: Path) -> None:
    result = CliRunner().invoke(app, ["track", "export", "--output", str(tmp_path / "lap.json")])

    assert result.exit_code == ExitCode.RUN_REJECTED
    assert "data fetch" in str(log_events(result.stderr)["reference_lap_refused"]["reason"])
    assert not (tmp_path / "lap.json").exists()


@pytest.mark.usefixtures("configured_environment")
def test_export_outside_a_git_repository_is_refused(data_dir: Path) -> None:
    store_session(data_dir, SyntheticSession())

    result = CliRunner().invoke(app, ["track", "export"])

    assert result.exit_code == ExitCode.RUN_REJECTED
