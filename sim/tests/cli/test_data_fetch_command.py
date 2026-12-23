import json
from collections.abc import Generator
from dataclasses import astuple
from datetime import UTC, datetime
from pathlib import Path

import pytest
from fake_server import FakeServer, Reply, running_server
from typer.testing import CliRunner

from neural_delta.cli.app import ExitCode, app
from neural_delta.platform.data_manifest import add_file
from neural_delta.telemetry import sources


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Generator[FakeServer]:
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    with running_server() as running:
        endpoints = sources.Endpoints(racetrack=f"{running.url}/track", openf1=f"{running.url}/v1")
        monkeypatch.setattr(sources, "DEFAULT_ENDPOINTS", endpoints)
        yield running


def log_events(text: str) -> list[dict[str, object]]:
    return [json.loads(line) for line in text.splitlines() if line.startswith("{")]


def store_every_file(data_dir: Path) -> list[Path]:
    track = sources.track_files(sources.INTERLAGOS_2026)
    session = sources.session_files(sources.INTERLAGOS_2026)
    others = sources.comparison_files(sources.INTERLAGOS_2026)
    paths = (*astuple(track), *astuple(session), *(path for files in others for path in astuple(files)))
    stored: list[Path] = []
    for path in paths:
        target = data_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(b"synthetic")
        add_file(
            data_dir,
            target,
            source="synthetic",
            url="https://example.invalid/file",
            license_name="CC0-1.0",
            downloaded_at=datetime.now(UTC),
        )
        stored.append(target)
    return stored


@pytest.mark.usefixtures("configured_environment")
def test_failed_download_ends_with_its_own_exit_code_and_a_cause_in_the_log(server: FakeServer, data_dir: Path) -> None:
    server.serve("centerline", Reply(status=400))

    result = CliRunner().invoke(app, ["data", "fetch", "interlagos-2026"])

    assert result.exit_code == ExitCode.DOWNLOAD_FAILED
    (event,) = [event for event in log_events(result.stderr) if event["event"] == "download_failed"]
    assert (event["code"], event["detail"]) == ("http_status", "400")
    assert not (data_dir / "manifest.json").exists()


@pytest.mark.usefixtures("configured_environment")
def test_stored_files_are_accepted_without_any_request(server: FakeServer, data_dir: Path) -> None:
    store_every_file(data_dir)

    result = CliRunner().invoke(app, ["data", "fetch", "interlagos-2026"])

    assert result.exit_code == 0, result.stderr
    assert server.requests == []


@pytest.mark.usefixtures("configured_environment")
def test_altered_file_is_refused_with_its_path(server: FakeServer, data_dir: Path) -> None:
    altered = store_every_file(data_dir)[0]
    altered.write_bytes(b"changed")

    result = CliRunner().invoke(app, ["data", "fetch", "interlagos-2026"])

    assert result.exit_code == ExitCode.RUN_REJECTED
    (event,) = [event for event in log_events(result.stderr) if event["event"] == "file_altered"]
    assert str(event["path"]).endswith("centerline.csv")
    assert server.requests == []
