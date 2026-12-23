import hashlib
import json
import os
import platform
import subprocess
import sysconfig
from importlib import metadata
from pathlib import Path
from typing import Any

import pytest
from mlflow import MlflowClient
from mlflow.entities import ViewType
from typer.testing import CliRunner

from neural_delta.cli.app import ExitCode, app

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("configured_environment")]

EMPTY_MANIFEST_SHA256 = hashlib.sha256(b'{"files":[],"schema_version":"1.0.0"}').hexdigest()
ENTRY_POINT = Path(sysconfig.get_path("scripts")) / "neural-delta"
TRACKED_PACKAGE_NAMES = (
    "build123d",
    "cadquery-ocp-novtk",
    "mlflow",
    "numpy",
    "pydantic",
    "pydantic-settings",
    "pygltflib",
    "scipy",
    "structlog",
    "typer",
)


def run_command(seed: int) -> subprocess.CompletedProcess[str]:
    user_environment = {name: value for name, value in os.environ.items() if not name.startswith("MLFLOW_")}
    return subprocess.run(
        [str(ENTRY_POINT), "experiment", "smoke", "--seed", str(seed)],
        env=user_environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def tracking_client(data_dir: Path) -> MlflowClient:
    return MlflowClient(tracking_uri=f"sqlite:///{(data_dir / 'mlflow' / 'mlflow.db').as_posix()}")


def current_commit(repository: Path) -> str:
    command = ["git", "rev-parse", "HEAD"]
    return subprocess.run(command, cwd=repository, capture_output=True, text=True, check=True).stdout.strip()


def test_smoke_records_every_required_field(git_repository: Path, data_dir: Path) -> None:
    result = run_command(7)

    assert result.returncode == 0, result.stderr
    run = tracking_client(data_dir).get_run(result.stdout.strip())
    assert run.info.status == "FINISHED"
    assert run.data.params == {"seed": "7", "sample_count": "10000"}
    assert set(run.data.metrics) == {"pi_estimate", "mean_squared_radius"}
    tags = {name: value for name, value in run.data.tags.items() if not name.startswith("mlflow.")}
    assert tags == {
        "nd.git_commit": current_commit(git_repository),
        "nd.git_dirty": "false",
        "nd.data_manifest_sha256": EMPTY_MANIFEST_SHA256,
        "nd.regulation_edition": "2026-C-Iss21",
        "nd.physics_model_version": "none",
        "nd.env.python": platform.python_version(),
        "nd.env.os": platform.platform(),
        **{f"nd.env.{name}": metadata.version(name) for name in TRACKED_PACKAGE_NAMES},
    }
    assert {name for name in run.data.tags if name.startswith("mlflow.")} == {"mlflow.runName"}


def test_every_log_line_is_json_and_carries_the_run_id_during_the_run(git_repository: Path) -> None:
    result = run_command(7)

    assert result.returncode == 0, result.stderr
    run_id = result.stdout.strip()
    lines: list[dict[str, Any]] = [json.loads(line) for line in result.stderr.splitlines()]
    assert result.stdout.splitlines() == [run_id]
    for line in lines:
        assert line["level"] in {"debug", "info", "warning", "error"}
        assert line["timestamp"].endswith("Z")
        assert line["event"]
    during_run = [line for line in lines if line["event"] in {"run_started", "run_finished"}]
    assert [line["event"] for line in during_run] == ["run_started", "run_finished"]
    assert {line["run_id"] for line in during_run} == {run_id}
    assert str(Path.home()) not in result.stderr.replace("\\\\", "\\")
    assert Path.home().as_posix() not in result.stderr


def test_unexpected_failure_is_still_logged_as_json(git_repository: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ND_MLFLOW_TRACKING_URI", "unsupported-scheme://tracking")

    result = run_command(7)

    assert result.returncode == ExitCode.UNEXPECTED_ERROR
    lines: list[dict[str, Any]] = [json.loads(line) for line in result.stderr.splitlines()]
    assert lines[-1]["event"] == "command_failed"
    assert result.stdout == ""


def test_artifacts_are_kept_inside_the_data_directory(git_repository: Path, data_dir: Path) -> None:
    result = CliRunner().invoke(app, ["experiment", "smoke", "--seed", "7"])

    run = tracking_client(data_dir).get_run(result.stdout.strip())
    assert str(run.info.artifact_uri).startswith((data_dir / "mlflow").resolve().as_uri())
    assert not (git_repository / "mlruns").exists()


def test_uncommitted_change_is_recorded_as_dirty(git_repository: Path, data_dir: Path) -> None:
    (git_repository / "untracked.txt").write_text("synthetic", encoding="utf-8")

    result = CliRunner().invoke(app, ["experiment", "smoke", "--seed", "7"])

    run = tracking_client(data_dir).get_run(result.stdout.strip())
    assert run.data.tags["nd.git_dirty"] == "true"


def test_recorded_metrics_depend_only_on_the_seed(git_repository: Path, data_dir: Path) -> None:
    runner = CliRunner()

    run_ids = [runner.invoke(app, ["experiment", "smoke", "--seed", seed]).stdout.strip() for seed in ("7", "7", "8")]

    client = tracking_client(data_dir)
    first, repeated, other = [client.get_run(run_id).data.metrics for run_id in run_ids]
    assert first == repeated
    assert first != other


def test_deleted_experiment_refuses_the_run_without_restoring_it(git_repository: Path, data_dir: Path) -> None:
    (data_dir / "mlflow").mkdir(parents=True)
    client = tracking_client(data_dir)
    experiment_id = client.create_experiment("smoke")
    client.delete_experiment(experiment_id)

    result = CliRunner().invoke(app, ["experiment", "smoke", "--seed", "7"])

    assert result.exit_code == ExitCode.RUN_REJECTED
    (line,) = [json.loads(line) for line in result.stderr.splitlines()]
    assert line["event"] == "experiment_deleted"
    assert line["experiment"] == "smoke"
    assert result.stdout == ""
    assert client.get_experiment(experiment_id).lifecycle_stage == "deleted"
    assert list(client.search_runs([experiment_id], run_view_type=ViewType.ALL)) == []


INVALID_MANIFESTS = {
    "empty object": (b"{}", "schema_version: Field required"),
    "not json": (b"not json", "manifest.json: Invalid JSON"),
    "not utf-8": (b"\xff", "manifest.json: Invalid JSON"),
}


@pytest.mark.parametrize(("content", "problem"), INVALID_MANIFESTS.values(), ids=INVALID_MANIFESTS.keys())
def test_invalid_manifest_refuses_the_run_without_opening_it(
    git_repository: Path,
    data_dir: Path,
    content: bytes,
    problem: str,
) -> None:
    data_dir.mkdir()
    (data_dir / "manifest.json").write_bytes(content)

    result = CliRunner().invoke(app, ["experiment", "smoke", "--seed", "7"])

    assert result.exit_code == ExitCode.RUN_REJECTED
    (line,) = [json.loads(line) for line in result.stderr.splitlines()]
    assert line["event"] == "manifest_invalid"
    assert line["problems"][0].startswith(problem)
    assert result.stdout == ""
    assert not (data_dir / "mlflow").exists()


def test_outside_a_git_repository_the_run_is_refused(data_dir: Path) -> None:
    result = CliRunner().invoke(app, ["experiment", "smoke", "--seed", "7"])

    assert result.exit_code == ExitCode.RUN_REJECTED
    (line,) = [json.loads(line) for line in result.stderr.splitlines()]
    assert line["event"] == "run_rejected"
    assert line["missing_fields"] == ["git_commit", "git_dirty"]
    assert result.stdout == ""
    assert not data_dir.exists()
