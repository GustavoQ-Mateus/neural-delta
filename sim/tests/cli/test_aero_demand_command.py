import json
from pathlib import Path

import pytest
from mlflow import MlflowClient
from telemetry_cases import EVENT, SyntheticSession, store_session
from typer.testing import CliRunner

from neural_delta.aero import demand
from neural_delta.cli.app import ExitCode, app
from neural_delta.platform.data_manifest import manifest_sha256
from neural_delta.telemetry import sources

SCENE = {
    "schema_version": "1.0.0",
    "provenance": {"regulation_edition": "2026-C-Iss21", "geometry_version": "9.9.9"},
    "reference": {"reference_area": 1.5},
    "modes": {
        "CORNER_MODE": {"lift_coefficient": -0.3, "drag_coefficient": 0.8},
        "STRAIGHT_MODE": {"lift_coefficient": -0.1, "drag_coefficient": 0.6},
    },
}


@pytest.fixture(autouse=True)
def synthetic_event(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sources, "INTERLAGOS_2026", EVENT)
    monkeypatch.setattr(demand, "CORNER_MINIMUM_LATERAL_ACCELERATION", 0.8 * demand.STANDARD_GRAVITY)


def scene_file(directory: Path, document: object = SCENE) -> Path:
    path = directory / "scene.json"
    path.write_text(json.dumps(document), encoding="utf-8")
    return path


@pytest.mark.integration
@pytest.mark.usefixtures("configured_environment", "git_repository")
def test_demand_reports_every_corner_and_the_straight_and_records_the_run(data_dir: Path, tmp_path: Path) -> None:
    store_session(data_dir, SyntheticSession())
    report = tmp_path / "report.txt"

    result = CliRunner().invoke(app, ["aero", "demand", "--scene", str(scene_file(tmp_path)), "--report", str(report)])

    assert result.exit_code == 0, result.stderr
    text = report.read_text(encoding="utf-8")
    assert text == result.stdout
    for expected in ("Assumptions", "76 kg supposed", "calculated minimum curvature line", "drag power", "Corners"):
        assert expected in text
    assert "77" not in text.split("Corners")[0]

    client = MlflowClient(tracking_uri=f"sqlite:///{(data_dir / 'mlflow' / 'mlflow.db').as_posix()}")
    experiment = client.get_experiment_by_name("aero-demand")
    assert experiment is not None
    (run,) = client.search_runs([experiment.experiment_id])
    assert run.data.params["seed"] == "none"
    assert run.data.params["mass_supposed_for_tyres_and_fuel_kg"] == "76.0"
    assert run.data.tags["nd.data_manifest_sha256"] == manifest_sha256(data_dir)
    assert run.data.tags["nd.geometry_version"] == "9.9.9"
    assert run.data.metrics["corner_count"] >= 1
    assert run.data.metrics["straight_drag_power_kw"] > 0
    artifacts = client.list_artifacts(run.info.run_id)  # pyright: ignore[reportUnknownMemberType]
    assert [artifact.path for artifact in artifacts] == ["aero_demand.txt"]
    assert "driver" not in json.dumps({**run.data.params, **run.data.tags}).lower()


@pytest.mark.parametrize(
    "document",
    [{}, {**SCENE, "modes": {"CORNER_MODE": {"lift_coefficient": -0.3, "drag_coefficient": 0.8}}}],
    ids=["not a scene", "one mode"],
)
@pytest.mark.usefixtures("configured_environment", "git_repository")
def test_demand_refuses_a_scene_it_cannot_read(document: object, data_dir: Path, tmp_path: Path) -> None:
    store_session(data_dir, SyntheticSession())

    result = CliRunner().invoke(app, ["aero", "demand", "--scene", str(scene_file(tmp_path, document))])

    assert result.exit_code == ExitCode.RESULT_INVALID
    assert "scene_refused" in result.stderr
    assert not (data_dir / "mlflow").exists()
