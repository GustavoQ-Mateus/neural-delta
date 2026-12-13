import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from nd_cfd import checkpoint, configuration, foam
from nd_cfd.checks import require_complete_refinement, require_valid_mesh, require_valid_surface
from nd_cfd.geometry import Geometry
from nd_cfd.parameters import Job, render_case_parameters
from nd_cfd.result import RESULT_ARCHIVE, write_result
from nd_cfd.state import STATE_FILE, RunState, load_state, save_state

CASE_TEMPLATE = Path(__file__).resolve().parent.parent / "case"
OPENFOAM_PACKAGE = "openfoam2606"


class ResumeError(Exception):
    pass


def execute(geometry: Geometry, job: Job, work: Path) -> Path:
    case = work / "case"
    checkpoints = work / "checkpoint"
    results = work / "result"
    if configuration.result_is_current(results / RESULT_ARCHIVE, job.case_configuration):
        print("result already written, nothing to do", flush=True)
        return results / RESULT_ARCHIVE
    _discard(results, results / RESULT_ARCHIVE, "result")
    shutil.rmtree(case, ignore_errors=True)
    if _can_resume(checkpoints, job):
        state, resumed_from = _resume(geometry, job, case, checkpoints)
        suffix = f".{len(state.resumed_from)}"
    else:
        _discard(checkpoints, checkpoints / checkpoint.MESH_ARCHIVE, "checkpoint")
        state, resumed_from = _prepare(geometry, job, case, checkpoints), 0
        suffix = ""
    _solve(job, case, checkpoints, resumed_from, case / "logs" / f"log.simpleFoam{suffix}")
    results.mkdir(parents=True, exist_ok=True)
    return write_result(case, results, geometry, job, state, _now())


def _can_resume(checkpoints: Path, job: Job) -> bool:
    has_mesh = (checkpoints / checkpoint.MESH_ARCHIVE).exists()
    return has_mesh and configuration.checkpoint_is_current(checkpoints, job.case_configuration)


def _discard(directory: Path, evidence: Path, what: str) -> None:
    if evidence.exists():
        print(f"ignoring the {what} of another case configuration", flush=True)
    shutil.rmtree(directory, ignore_errors=True)


def _new_state(geometry: Geometry, job: Job) -> RunState:
    package = subprocess.run(
        ["dpkg-query", "--show", "--showformat=${Version}", OPENFOAM_PACKAGE],
        capture_output=True,
        text=True,
        check=True,
    ).stdout
    return RunState(
        geometry_version=geometry.version,
        mode=job.mode,
        mesh=job.mesh.name,
        cores=job.cores,
        stl_sha256=geometry.stl_sha256,
        started_at=_now(),
        openfoam_package=package,
    )


def _prepare(geometry: Geometry, job: Job, case: Path, checkpoints: Path) -> RunState:
    shutil.copytree(CASE_TEMPLATE, case)
    surface_directory = case / "constant" / "triSurface"
    surface_directory.mkdir(parents=True)
    shutil.copyfile(geometry.stl_path, surface_directory / "car.stl")
    _write_parameters(geometry, job, case)
    logs = case / "logs"
    _check_surface(case, logs)
    foam.run(["surfaceFeatureExtract"], case, logs / "log.surfaceFeatureExtract")
    foam.run(["blockMesh"], case, logs / "log.blockMesh")
    foam.run(["decomposePar"], case, logs / "log.decomposePar")
    meshing_log = foam.run(foam.parallel(job.cores, "snappyHexMesh", "-overwrite"), case, logs / "log.snappyHexMesh")
    require_complete_refinement(meshing_log)
    for processor in sorted(case.glob("processor*")):
        shutil.copytree(case / "0.orig", processor / "0", dirs_exist_ok=True)
    mesh_log = foam.run(foam.parallel(job.cores, "checkMesh"), case, logs / "log.checkMesh")
    state = _new_state(geometry, job)
    state.mesh_cell_count = require_valid_mesh(mesh_log)
    foam.run(foam.parallel(job.cores, "potentialFoam", "-writephi"), case, logs / "log.potentialFoam")
    save_state(case, state)
    configuration.mark_checkpoint(checkpoints, job.case_configuration)
    checkpoint.archive_mesh(case, checkpoints)
    return state


def _resume(geometry: Geometry, job: Job, case: Path, checkpoints: Path) -> tuple[RunState, int]:
    resumed_from = checkpoint.restore(case, checkpoints, before=job.iterations)
    state = load_state(case)
    expected = (geometry.version, job.mode, job.mesh.name, job.cores, geometry.stl_sha256)
    if state.identity() != expected:
        raise ResumeError(f"the checkpoint belongs to {state.identity()}, not to {expected}")
    state.resumed_from.append(resumed_from)
    _write_parameters(geometry, job, case)
    save_state(case, state)
    print(f"resuming from iteration {resumed_from}", flush=True)
    return state, resumed_from


def _solve(job: Job, case: Path, checkpoints: Path, resumed_from: int, log: Path) -> None:
    archived = resumed_from
    extra = [case / "logs", case / "postProcessing", case / STATE_FILE]

    def archive_when_complete() -> None:
        nonlocal archived
        complete = checkpoint.latest_complete_time(case, log.read_text(encoding="utf-8", errors="replace"))
        if complete is None or complete <= archived:
            return
        checkpoint.archive_state(case, checkpoints, complete, extra)
        archived = complete
        print(f"checkpoint written at iteration {complete}", flush=True)

    foam.run(foam.parallel(job.cores, "simpleFoam"), case, log, archive_when_complete)


def _check_surface(case: Path, logs: Path) -> None:
    scratch = case / "surfaceCheck"
    scratch.mkdir()
    command = ["surfaceCheck", "-checkSelfIntersection", "../constant/triSurface/car.stl"]
    require_valid_surface(foam.run(command, scratch, logs / "log.surfaceCheck"))
    shutil.rmtree(scratch)


def _write_parameters(geometry: Geometry, job: Job, case: Path) -> None:
    target = case / "system" / "caseParameters"
    target.write_text(render_case_parameters(geometry, job), encoding="utf-8", newline="\n")


def _now() -> str:
    return datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
