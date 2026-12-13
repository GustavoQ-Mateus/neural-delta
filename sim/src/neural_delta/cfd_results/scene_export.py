import hashlib
import json
import re
import tempfile
from collections import Counter
from collections.abc import Mapping, Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from neural_delta.aero.force_model import AeroCoefficients, AeroForceModel
from neural_delta.aero.mode import MAXIMUM_MODE_TRANSITION_SECONDS, AeroMode
from neural_delta.cfd_results.archive import ArchiveRefusedError, extract_result
from neural_delta.cfd_results.case_fields import (
    Streamline,
    SurfacePressure,
    WakePlane,
    read_streamlines,
    read_surface_pressure,
    read_wake,
)
from neural_delta.cfd_results.case_output import CaseOutput, read_case_output
from neural_delta.cfd_results.convergence import ConvergenceReport, check_convergence
from neural_delta.cfd_results.registration import CFD_EXPERIMENT_NAME, RESULT_ARCHIVE_NAME, RESULT_SHA256_TAG
from neural_delta.cfd_results.scene_elements import (
    PRESSURE_ATTRIBUTE,
    RATIO_DECIMALS,
    add_pressure,
    force_curve,
    reduce_streamlines,
)
from neural_delta.cfd_results.text_table import MalformedOutputError
from neural_delta.geometry.export import GEOMETRY_DIRECTORY, GeometryDescription, load_geometry
from neural_delta.geometry.gltf import read_glb, write_glb
from neural_delta.platform.data_manifest import ManifestEntry, load_manifest
from neural_delta.platform.experiments import find_latest_run_id

MAXIMUM_SCENE_BYTES = 10 * 1024 * 1024
SCENE_FILE_NAME = "scene.json"
SCENE_SCHEMA_VERSION = "1.0.0"
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
COEFFICIENT_DECIMALS = 6
REFERENCE_AREA_TOLERANCE = 1e-6
COMMIT_PATTERN = re.compile(r"^[0-9a-f]{40}$")


class SceneExportError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"scene export refused: {reason}")
        self.reason = reason


class SceneTooLargeError(SceneExportError):
    pass


@dataclass(frozen=True, slots=True)
class SceneExport:
    directory: Path
    sizes: Mapping[str, int]
    maximum_pressure_distance: float


@dataclass(frozen=True, slots=True)
class _ModeRun:
    output: CaseOutput
    report: ConvergenceReport
    surface: SurfacePressure
    streamlines: list[Streamline]
    wake: WakePlane
    archive_sha256: str
    mlflow_run_id: str


def export_scene(
    result_directories: Sequence[Path],
    *,
    output: Path,
    data_dir: Path,
    tracking_uri: str,
    generator_commit: str,
    generated_at: datetime,
) -> SceneExport:
    if not COMMIT_PATTERN.match(generator_commit):
        raise SceneExportError("the generator commit must be a full 40 character hash")
    if generated_at.tzinfo is None:
        raise SceneExportError("the generation time must carry a time zone")
    runs = _load_runs(result_directories, data_dir, tracking_uri)
    corner, straight = runs[AeroMode.CORNER_MODE], runs[AeroMode.STRAIGHT_MODE]
    meta = corner.output.meta
    _require_same_conditions(corner, straight)
    geometry = _load_geometry(data_dir, meta.geometry_version)
    if abs(geometry.description.reference_area - meta.reference_area) > REFERENCE_AREA_TOLERANCE:
        raise SceneExportError("the reference area of the runs is not the one of the geometry")
    model = AeroForceModel(
        reference_area=meta.reference_area,
        air_density=meta.air_density,
        corner_mode=_coefficients(corner),
        straight_mode=_coefficients(straight),
    )
    files: dict[str, bytes] = {}
    entries: dict[str, Any] = {}
    maximum_distance = 0.0
    for mode, run in runs.items():
        glb, distance, entries[mode.value] = _mode_entry(mode, run, geometry, model)
        files[f"{mode.value}.glb"] = glb
        maximum_distance = max(maximum_distance, distance)
    scene = {
        "schema_version": SCENE_SCHEMA_VERSION,
        "provenance": {
            "regulation_edition": geometry.description.regulation_edition,
            "geometry_version": meta.geometry_version,
            "generator_git_commit": generator_commit,
            "generated_at": generated_at.astimezone(UTC).strftime(TIMESTAMP_FORMAT),
        },
        "reference": {
            "reference_area": meta.reference_area,
            "reference_speed": meta.reference_speed,
            "air_density": meta.air_density,
        },
        "modes": entries,
        "mode_transition_seconds": MAXIMUM_MODE_TRANSITION_SECONDS,
    }
    files[SCENE_FILE_NAME] = json.dumps(scene, separators=(",", ":")).encode("utf-8")
    total = sum(len(content) for content in files.values())
    if total > MAXIMUM_SCENE_BYTES:
        raise SceneTooLargeError(f"the scene files total {total} bytes, above the {MAXIMUM_SCENE_BYTES} byte limit")
    output.mkdir(parents=True, exist_ok=True)
    for name, content in files.items():
        (output / name).write_bytes(content)
    return SceneExport(
        directory=output,
        sizes={name: len(content) for name, content in files.items()},
        maximum_pressure_distance=maximum_distance,
    )


@dataclass(frozen=True, slots=True)
class _Geometry:
    description: GeometryDescription
    directory: Path


def _load_runs(result_directories: Sequence[Path], data_dir: Path, tracking_uri: str) -> dict[AeroMode, _ModeRun]:
    runs = {directory: _load_run(directory, data_dir, tracking_uri) for directory in result_directories}
    modes = Counter(run.output.meta.mode for run in runs.values())
    if modes != Counter(AeroMode):
        raise SceneExportError("the scene needs exactly one result for each mode")
    return {AeroMode(run.output.meta.mode): run for run in sorted(runs.values(), key=lambda run: run.output.meta.mode)}


def _load_run(directory: Path, data_dir: Path, tracking_uri: str) -> _ModeRun:
    archive = directory / RESULT_ARCHIVE_NAME
    if not archive.is_file():
        raise SceneExportError(f"{directory.name} has no {RESULT_ARCHIVE_NAME}")
    entry = _manifest_entry(data_dir, archive)
    archive_sha256 = hashlib.sha256(archive.read_bytes()).hexdigest()
    if archive_sha256 != entry.sha256:
        raise SceneExportError(f"the hash of {archive.name} in {directory.name} differs from the data manifest")
    try:
        with tempfile.TemporaryDirectory() as extracted:
            case = extract_result(archive, Path(extracted))
            output = read_case_output(case)
            surface, streamlines, wake = (
                read_surface_pressure(case),
                read_streamlines(case),
                read_wake(case, output.meta),
            )
    except (ArchiveRefusedError, MalformedOutputError) as error:
        raise SceneExportError(f"{directory.name}: {error}") from None
    report = check_convergence(output)
    meta = output.meta
    if not report.converged:
        raise SceneExportError(f"the {meta.mode.value} run on mesh {meta.mesh} did not converge")
    run_id = find_latest_run_id(
        tracking_uri,
        CFD_EXPERIMENT_NAME,
        {
            "nd.geometry_version": meta.geometry_version,
            "nd.aero.mode": meta.mode.value,
            "nd.cfd.mesh": meta.mesh,
            RESULT_SHA256_TAG: archive_sha256,
        },
    )
    if run_id is None:
        raise SceneExportError(
            f"MLflow has no run for {meta.mode.value} on mesh {meta.mesh} with the hash of this result, "
            "run aero postprocess on it again"
        )
    return _ModeRun(output, report, surface, streamlines, wake, archive_sha256, run_id)


def _manifest_entry(data_dir: Path, archive: Path) -> ManifestEntry:
    root, resolved = data_dir.resolve(), archive.resolve()
    if resolved.is_relative_to(root):
        relative = resolved.relative_to(root).as_posix()
        for entry in load_manifest(data_dir).files:
            if entry.path == relative:
                return entry
    raise SceneExportError(f"{archive.parent.name} is not in the data manifest, run aero postprocess first")


def _require_same_conditions(first: _ModeRun, second: _ModeRun) -> None:
    one, other = first.output.meta, second.output.meta
    for name in ("geometry_version", "reference_speed", "reference_area", "air_density"):
        if getattr(one, name) != getattr(other, name):
            raise SceneExportError(f"the two modes differ in {name}, {getattr(one, name)} and {getattr(other, name)}")


def _load_geometry(data_dir: Path, version: str) -> _Geometry:
    directory = data_dir / GEOMETRY_DIRECTORY / version
    try:
        return _Geometry(description=load_geometry(directory), directory=directory)
    except FileNotFoundError:
        raise SceneExportError(f"there is no geometry {version} in the data directory") from None


def _coefficients(run: _ModeRun) -> AeroCoefficients:
    return AeroCoefficients(lift_coefficient=run.report.lift.mean, drag_coefficient=run.report.drag.mean)


def _mode_entry(
    mode: AeroMode,
    run: _ModeRun,
    geometry: _Geometry,
    model: AeroForceModel,
) -> tuple[bytes, float, dict[str, Any]]:
    meta = run.output.meta
    files = geometry.description.modes[mode]
    if files.stl.sha256 != meta.stl_sha256:
        raise SceneExportError(f"the geometry {meta.geometry_version} is not the one the {mode.value} run used")
    source = (geometry.directory / files.glb.path).read_bytes()
    if hashlib.sha256(source).hexdigest() != files.glb.sha256:
        raise SceneExportError(f"{files.glb.path} differs from the hash in geometry.json")
    pressure = add_pressure(read_glb(source), run.surface)
    glb = write_glb(pressure.meshes)
    lines = reduce_streamlines(run.streamlines, reference_speed=meta.reference_speed, cut_x=meta.wake_grid.x)
    if not lines:
        raise SceneExportError(f"no streamline of the {mode.value} run reaches the wake plane")
    entry = {
        "geometry": {"path": f"{mode.value}.glb", "sha256": hashlib.sha256(glb).hexdigest()},
        "lift_coefficient": round(run.report.lift.mean, COEFFICIENT_DECIMALS),
        "drag_coefficient": round(run.report.drag.mean, COEFFICIENT_DECIMALS),
        "force_curve": [asdict(point) for point in force_curve(model, mode)],
        "streamlines": {
            "origin": "computed",
            "lines": [{"points": list(line.points), "speed_ratio": list(line.speed_ratio)} for line in lines],
        },
        "pressure_map": {
            "origin": "computed",
            "attribute": PRESSURE_ATTRIBUTE,
            "minimum": pressure.minimum,
            "maximum": pressure.maximum,
        },
        "wake": {
            "origin": "computed",
            "z": run.wake.z,
            "x_range": list(run.wake.x_range),
            "y_range": list(run.wake.y_range),
            "columns": run.wake.columns,
            "rows": run.wake.rows,
            "speed_ratio": np.round(run.wake.speed_ratio, RATIO_DECIMALS).reshape(-1).tolist(),
        },
        "cfd": {
            "mlflow_run_id": run.mlflow_run_id,
            "openfoam_version": meta.openfoam_version,
            "mesh_cell_count": meta.mesh_cell_count,
            "result_sha256": run.archive_sha256,
        },
    }
    return glb, pressure.maximum_distance, entry
