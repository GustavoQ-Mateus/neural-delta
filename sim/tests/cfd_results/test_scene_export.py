import hashlib
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from cfd_cases import CONVERGED_ITERATIONS, GEOMETRY_VERSION, STL_SHA256, write_result_folder
from geometry_cases import REFERENCE_AREA, REGULATION_EDITION, write_geometry_folder
from jsonschema import Draft202012Validator

from neural_delta.aero.mode import MAXIMUM_MODE_TRANSITION_SECONDS, AeroMode
from neural_delta.cfd_results.postprocess import postprocess
from neural_delta.cfd_results.scene_elements import MAXIMUM_STREAMLINES, PRESSURE_ATTRIBUTE
from neural_delta.cfd_results.scene_export import (
    MAXIMUM_SCENE_BYTES,
    SceneExport,
    SceneExportError,
    SceneTooLargeError,
    export_scene,
)
from neural_delta.geometry.gltf import read_glb

pytestmark = pytest.mark.integration

SCHEMA_PATH = Path(__file__).resolve().parents[3] / "docs" / "contratos" / "aero-scene.schema.json"
GENERATED_AT = datetime(2026, 12, 9, 15, 0, 0, tzinfo=UTC)
GENERATOR_COMMIT = "d" * 40
BUCKET_URL = "https://example-results.s3.us-east-1.amazonaws.com"
EXPECTED_FILES = {"scene.json", "CORNER_MODE.glb", "STRAIGHT_MODE.glb"}


@dataclass(frozen=True, slots=True)
class Inputs:
    data_dir: Path
    tracking_uri: str
    folders: list[Path]
    run_ids: tuple[str, ...]


def build_inputs(
    root: Path,
    *,
    iterations: int = CONVERGED_ITERATIONS,
    geometry_stl: dict[AeroMode, str] | None = None,
    register: bool = True,
) -> Inputs:
    data_dir = root / "data"
    folders = [
        write_result_folder(
            data_dir, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20, iterations=iterations, with_fields=True
        ),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-1.60, iterations=iterations, with_fields=True
        ),
    ]
    write_geometry_folder(data_dir, GEOMETRY_VERSION, geometry_stl or STL_SHA256)
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"
    run_ids: tuple[str, ...] = ()
    if register:
        outcome = postprocess(
            folders,
            bucket_url=BUCKET_URL,
            data_dir=data_dir,
            tracking_uri=tracking_uri,
            code_commit="b" * 40,
            code_dirty=False,
            environment={"python": "3.14"},
        )
        run_ids = outcome.run_ids
    return Inputs(data_dir=data_dir, tracking_uri=tracking_uri, folders=folders, run_ids=run_ids)


def export(inputs: Inputs, output: Path, folders: list[Path] | None = None) -> SceneExport:
    return export_scene(
        folders if folders is not None else inputs.folders,
        output=output,
        data_dir=inputs.data_dir,
        tracking_uri=inputs.tracking_uri,
        generator_commit=GENERATOR_COMMIT,
        generated_at=GENERATED_AT,
    )


@pytest.fixture(scope="module")
def inputs(tmp_path_factory: pytest.TempPathFactory) -> Inputs:
    return build_inputs(tmp_path_factory.mktemp("scene_inputs"))


@pytest.fixture(scope="module")
def exported(inputs: Inputs, tmp_path_factory: pytest.TempPathFactory) -> Path:
    output = tmp_path_factory.mktemp("scene_output") / "aero"
    export(inputs, output)
    return output


def scene_of(output: Path) -> dict[str, Any]:
    return json.loads((output / "scene.json").read_bytes())


def test_the_output_has_the_scene_and_one_glb_per_mode_and_nothing_else(exported: Path) -> None:
    assert {path.name for path in exported.iterdir()} == EXPECTED_FILES


def test_the_scene_validates_against_the_contract(exported: Path) -> None:
    schema: dict[str, Any] = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    scene: dict[str, Any] = scene_of(exported)

    problems = [error.message for error in Draft202012Validator(schema).iter_errors(scene)]  # pyright: ignore[reportUnknownMemberType]

    assert problems == []


@pytest.mark.parametrize("mode", list(AeroMode))
def test_every_streamline_has_three_coordinates_per_point_and_one_speed_ratio_per_point(
    exported: Path,
    mode: AeroMode,
) -> None:
    lines = scene_of(exported)["modes"][mode.value]["streamlines"]["lines"]

    assert 1 <= len(lines) <= MAXIMUM_STREAMLINES
    for line in lines:
        assert len(line["points"]) % 3 == 0
        assert len(line["points"]) == 3 * len(line["speed_ratio"])


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_wake_has_rows_times_columns_values(exported: Path, mode: AeroMode) -> None:
    wake = scene_of(exported)["modes"][mode.value]["wake"]

    assert (wake["columns"], wake["rows"]) == (5, 4)
    assert len(wake["speed_ratio"]) == wake["rows"] * wake["columns"]
    assert wake["z"] == pytest.approx(-4.7)
    assert wake["x_range"] == pytest.approx([-1.0, 1.0])
    assert wake["y_range"] == pytest.approx([0.0, 0.9])


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_hash_of_each_glb_in_the_scene_is_the_hash_of_the_file(exported: Path, mode: AeroMode) -> None:
    geometry = scene_of(exported)["modes"][mode.value]["geometry"]

    assert geometry["path"] == f"{mode.value}.glb"
    assert hashlib.sha256((exported / geometry["path"]).read_bytes()).hexdigest() == geometry["sha256"]


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_glb_has_the_pressure_coefficient_of_the_nearest_face_on_every_vertex(
    exported: Path,
    mode: AeroMode,
) -> None:
    meshes = {mesh.name: mesh for mesh in read_glb((exported / f"{mode.value}.glb").read_bytes())}

    assert meshes["body"].extra_attributes[PRESSURE_ATTRIBUTE].tolist() == [-1.0, 0.5, 1.0]
    for name, mesh in meshes.items():
        values = mesh.extra_attributes[PRESSURE_ATTRIBUTE]
        assert len(values) == len(mesh.positions)
        if name != "body":
            assert values.tolist() == [-2.0, -2.0, -2.0]
    pressure_map = scene_of(exported)["modes"][mode.value]["pressure_map"]
    assert (pressure_map["minimum"], pressure_map["maximum"]) == (-2.0, 1.0)
    assert pressure_map["attribute"] == PRESSURE_ATTRIBUTE


@pytest.mark.parametrize(
    ("mode", "drag_coefficient", "downforce_coefficient"),
    [(AeroMode.CORNER_MODE, 0.90, 2.20), (AeroMode.STRAIGHT_MODE, 0.70, 1.60)],
)
def test_the_force_curve_follows_the_square_of_the_speed_with_the_coefficients_of_the_mode(
    exported: Path,
    mode: AeroMode,
    drag_coefficient: float,
    downforce_coefficient: float,
) -> None:
    entry = scene_of(exported)["modes"][mode.value]
    curve = entry["force_curve"]
    speeds = [point["speed"] for point in curve]

    assert speeds[0] == 0.0
    assert speeds[-1] == 100.0
    assert speeds == sorted(speeds)
    assert max(later - earlier for earlier, later in zip(speeds, speeds[1:], strict=False)) <= 5.0
    pressure_at_the_top = 0.5 * 1.225 * 100.0**2 * REFERENCE_AREA
    assert curve[-1]["downforce"] == pytest.approx(downforce_coefficient * pressure_at_the_top, abs=0.01)
    assert curve[-1]["drag"] == pytest.approx(drag_coefficient * pressure_at_the_top, abs=0.01)
    assert entry["lift_coefficient"] == pytest.approx(-downforce_coefficient)
    assert entry["drag_coefficient"] == pytest.approx(drag_coefficient)


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_cfd_block_points_to_the_recorded_run_and_to_the_hash_of_the_registered_archive(
    exported: Path,
    inputs: Inputs,
    mode: AeroMode,
) -> None:
    cfd = scene_of(exported)["modes"][mode.value]["cfd"]
    archive = next(folder for folder in inputs.folders if folder.parent.name == mode.value) / "result.tar.gz"

    assert cfd["mlflow_run_id"] in inputs.run_ids
    assert cfd["openfoam_version"] == "v2606"
    assert cfd["mesh_cell_count"] == 1_000_000
    assert cfd["result_sha256"] == hashlib.sha256(archive.read_bytes()).hexdigest()


def test_the_provenance_and_the_reference_come_from_the_geometry_and_the_runs(exported: Path) -> None:
    scene = scene_of(exported)

    assert scene["provenance"] == {
        "regulation_edition": REGULATION_EDITION,
        "geometry_version": GEOMETRY_VERSION,
        "generator_git_commit": GENERATOR_COMMIT,
        "generated_at": "2026-12-09T15:00:00Z",
    }
    assert scene["reference"] == {"reference_area": REFERENCE_AREA, "reference_speed": 70.0, "air_density": 1.225}
    assert scene["mode_transition_seconds"] == MAXIMUM_MODE_TRANSITION_SECONDS


def test_the_scene_files_together_stay_under_the_size_limit(exported: Path) -> None:
    assert sum(path.stat().st_size for path in exported.iterdir()) <= MAXIMUM_SCENE_BYTES == 10 * 1024 * 1024


def test_exporting_twice_with_the_same_inputs_writes_the_same_bytes(
    inputs: Inputs,
    exported: Path,
    tmp_path: Path,
) -> None:
    second = tmp_path / "again"

    export(inputs, second)

    for name in EXPECTED_FILES:
        assert (second / name).read_bytes() == (exported / name).read_bytes()


def test_a_run_that_did_not_converge_is_refused_and_nothing_is_written(tmp_path: Path) -> None:
    unconverged = build_inputs(tmp_path, iterations=300)

    with pytest.raises(SceneExportError, match="converge"):
        export(unconverged, tmp_path / "aero")

    assert not (tmp_path / "aero").exists()


def test_a_result_that_was_not_registered_by_postprocess_is_refused(tmp_path: Path) -> None:
    unregistered = build_inputs(tmp_path, register=False)

    with pytest.raises(SceneExportError, match="postprocess"):
        export(unregistered, tmp_path / "aero")

    assert not (tmp_path / "aero").exists()


def test_an_archive_that_changed_after_it_was_registered_is_refused(inputs: Inputs, tmp_path: Path) -> None:
    changed = build_inputs(tmp_path)
    archive = changed.folders[0] / "result.tar.gz"
    archive.write_bytes(archive.read_bytes() + b"x")

    with pytest.raises(SceneExportError, match="hash"):
        export(changed, tmp_path / "aero")

    assert not (tmp_path / "aero").exists()


def test_a_geometry_that_is_not_the_one_the_run_used_is_refused(tmp_path: Path) -> None:
    other = build_inputs(tmp_path, geometry_stl={AeroMode.CORNER_MODE: "9" * 64, AeroMode.STRAIGHT_MODE: "8" * 64})

    with pytest.raises(SceneExportError, match="geometry"):
        export(other, tmp_path / "aero")

    assert not (tmp_path / "aero").exists()


def test_the_scene_needs_one_result_per_mode(inputs: Inputs, tmp_path: Path) -> None:
    with pytest.raises(SceneExportError, match="each mode"):
        export(inputs, tmp_path / "aero", folders=inputs.folders[:1])

    with pytest.raises(SceneExportError, match="each mode"):
        export(inputs, tmp_path / "aero", folders=[inputs.folders[0], inputs.folders[0]])


def test_a_run_that_mlflow_does_not_know_is_refused(inputs: Inputs, tmp_path: Path) -> None:
    unknown = Inputs(
        data_dir=inputs.data_dir,
        tracking_uri=f"sqlite:///{(tmp_path / 'empty.db').as_posix()}",
        folders=inputs.folders,
        run_ids=(),
    )

    with pytest.raises(SceneExportError, match="MLflow"):
        export(unknown, tmp_path / "aero")


def test_a_newer_run_of_another_result_of_the_same_mode_and_mesh_is_not_the_one_of_the_scene(tmp_path: Path) -> None:
    original = build_inputs(tmp_path)
    other = write_result_folder(tmp_path / "other" / "data", mode=AeroMode.CORNER_MODE, drag=0.95, lift=-2.20)
    rerun = original.data_dir / "cfd" / "rerun"
    rerun.mkdir()
    (rerun / "result.tar.gz").write_bytes((other / "result.tar.gz").read_bytes())
    postprocess(
        [rerun],
        bucket_url=BUCKET_URL,
        data_dir=original.data_dir,
        tracking_uri=original.tracking_uri,
        code_commit="b" * 40,
        code_dirty=False,
        environment={"python": "3.14"},
    )

    export(original, tmp_path / "aero")

    cfd = scene_of(tmp_path / "aero")["modes"][AeroMode.CORNER_MODE.value]["cfd"]
    assert cfd["mlflow_run_id"] == original.run_ids[0]


def test_scene_files_above_the_size_limit_are_refused_and_nothing_is_written(
    inputs: Inputs,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr("neural_delta.cfd_results.scene_export.MAXIMUM_SCENE_BYTES", 1000)

    with pytest.raises(SceneTooLargeError, match="1000"):
        export(inputs, tmp_path / "aero")

    assert not (tmp_path / "aero").exists()
