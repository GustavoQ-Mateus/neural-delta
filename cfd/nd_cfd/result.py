import json
import os
import shutil
import tarfile
from dataclasses import asdict
from pathlib import Path

from nd_cfd import parameters, settings
from nd_cfd.geometry import Geometry
from nd_cfd.parameters import Job
from nd_cfd.segments import merge_segments
from nd_cfd.state import RunState
from nd_cfd.streamlines import streamlines_csv

RESULT_ARCHIVE = "result.tar.gz"
MERGED_FILES = {"forces": "coefficient.dat", "residuals": "solverInfo.dat"}
SAMPLED_DIRECTORIES = ("surface", "wake")
STREAMLINE_OUTPUT = "sets/streamlines"
STREAMLINE_FILE = "streamlines.csv"


def write_result(case: Path, results: Path, geometry: Geometry, job: Job, state: RunState, finished_at: str) -> Path:
    staging = results / "staging"
    shutil.rmtree(staging, ignore_errors=True)
    outputs = case / "postProcessing"
    for name, file_name in MERGED_FILES.items():
        target = staging / "postProcessing" / name / file_name
        target.parent.mkdir(parents=True)
        target.write_text(merge_segments(outputs / name, file_name), encoding="utf-8", newline="\n")
    for name in SAMPLED_DIRECTORIES:
        shutil.copytree(_latest(outputs / name), staging / "postProcessing" / name)
    _write_streamlines(_latest(outputs / STREAMLINE_OUTPUT), staging / "postProcessing" / "streamlines")
    shutil.copytree(case / "logs", staging / "logs")
    meta = case_meta(geometry, job, state, finished_at)
    (staging / "case-meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")
    archive_path = results / RESULT_ARCHIVE
    partial = results / f"{RESULT_ARCHIVE}.part"
    with tarfile.open(partial, "w:gz") as archive:
        for member in sorted(staging.iterdir()):
            archive.add(member, arcname=member.name)
    partial.replace(archive_path)
    shutil.rmtree(staging)
    return archive_path


def _latest(function_directory: Path) -> Path:
    return max(function_directory.iterdir(), key=lambda directory: float(directory.name))


def _write_streamlines(source: Path, target: Path) -> None:
    (vtp_file,) = source.glob("*.vtp")
    target.mkdir(parents=True)
    (target / STREAMLINE_FILE).write_text(streamlines_csv(vtp_file), encoding="utf-8", newline="\n")


def case_meta(geometry: Geometry, job: Job, state: RunState, finished_at: str) -> dict[str, object]:
    return {
        "openfoam_version": os.environ.get("WM_PROJECT_VERSION"),
        "openfoam_package": state.openfoam_package,
        "base_image": os.environ.get("ND_BASE_IMAGE"),
        "case_git_commit": os.environ.get("ND_GIT_COMMIT") or None,
        "case_configuration": job.case_configuration,
        "geometry_version": geometry.version,
        "regulation_edition": geometry.regulation_edition,
        "mode": job.mode,
        "mesh": job.mesh.name,
        "mesh_cell_count": state.mesh_cell_count,
        "stl_sha256": geometry.stl_sha256,
        "started_at": state.started_at,
        "finished_at": finished_at,
        "iterations": job.iterations,
        "cores": job.cores,
        "resumed_from_iterations": state.resumed_from,
        "half_car": False,
        "reference_speed": settings.REFERENCE_SPEED,
        "reference_area": geometry.reference_area,
        "reference_length": parameters.reference_length(geometry),
        "centre_of_rotation": parameters.centre_of_rotation(geometry),
        "air_density": settings.AIR_DENSITY,
        "kinematic_viscosity": settings.KINEMATIC_VISCOSITY,
        "ground_height": geometry.ground_height,
        "wake_grid": asdict(parameters.wake_grid(geometry)),
        "mesh_settings": asdict(job.mesh),
    }
