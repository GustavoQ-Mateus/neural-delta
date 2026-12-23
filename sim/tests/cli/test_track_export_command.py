import json
from pathlib import Path

import pytest
from telemetry_cases import (
    EVENT,
    RIVAL_NUMBER,
    SyntheticSession,
    rival_location_rows,
    rival_times,
    store_session,
)
from typer.testing import CliRunner

from neural_delta.cli.app import ExitCode, app
from neural_delta.telemetry import sources
from neural_delta.telemetry.sources import comparison_files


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


def web_files(repository: Path) -> tuple[Path, Path]:
    directory = repository / "web" / "public" / "track"
    return directory / "lap.json", directory / "session.json"


@pytest.mark.usefixtures("configured_environment")
def test_export_writes_both_web_files_from_the_same_data_and_code(data_dir: Path, git_repository: Path) -> None:
    store_session(data_dir, SyntheticSession())
    lap_file, session_file = web_files(git_repository)

    result = CliRunner().invoke(app, ["track", "export"])

    assert result.exit_code == 0, result.stderr
    lap, session = json.loads(lap_file.read_bytes()), json.loads(session_file.read_bytes())
    assert session["provenance"] == lap["provenance"]
    assert [driver["id"] for driver in session["drivers"]] == ["A", "B"]
    comparison = log_events(result.stderr)["comparison_lap_aligned"]
    assert comparison["lap"] == "B"
    assert comparison["positions_not_advancing"] == 0
    assert comparison["sector_line_errors"] == pytest.approx([0.0, 0.0], abs=0.1)


@pytest.mark.usefixtures("configured_environment")
def test_refused_comparison_lap_writes_only_the_lap_file_and_removes_the_old_session_file(
    data_dir: Path,
    git_repository: Path,
) -> None:
    times = rival_times(-5.0)
    with_a_gap = times[(times < 20.0) | (times > 21.8)]
    store_session(data_dir, SyntheticSession(rival_location=rival_location_rows(with_a_gap)))
    lap_file, session_file = web_files(git_repository)
    session_file.parent.mkdir(parents=True)
    session_file.write_text("{}", encoding="utf-8")

    result = CliRunner().invoke(app, ["track", "export"])

    assert result.exit_code == ExitCode.RESULT_INVALID, result.stderr
    assert lap_file.exists()
    assert not session_file.exists()
    refusal = log_events(result.stderr)["session_export_refused"]
    assert refusal["code"] == "telemetry_gap"
    assert str(refusal["reason"]).startswith("lap B:")
    assert str(RIVAL_NUMBER) not in json.dumps(refusal)


@pytest.mark.usefixtures("configured_environment")
def test_export_without_the_files_of_the_other_cars_writes_the_lap_and_says_which_command_to_run(
    data_dir: Path,
    git_repository: Path,
) -> None:
    store_session(data_dir, SyntheticSession())
    (data_dir / comparison_files(EVENT)[0].car_data).unlink()
    lap_file, session_file = web_files(git_repository)

    result = CliRunner().invoke(app, ["track", "export"])

    assert result.exit_code == ExitCode.RUN_REJECTED, result.stderr
    assert lap_file.exists()
    assert not session_file.exists()
    assert "data fetch" in str(log_events(result.stderr)["session_export_refused"]["reason"])


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize("name", ["session.json", "Session.JSON"])
def test_output_with_the_name_of_the_session_file_is_refused_without_writing(
    data_dir: Path,
    git_repository: Path,
    tmp_path: Path,
    name: str,
) -> None:
    store_session(data_dir, SyntheticSession())
    output = tmp_path / "web" / name

    result = CliRunner().invoke(app, ["track", "export", "--output", str(output)])

    assert result.exit_code == ExitCode.RUN_REJECTED, result.stderr
    assert not output.exists()
    assert "session file" in str(log_events(result.stderr)["track_export_refused"]["reason"])
