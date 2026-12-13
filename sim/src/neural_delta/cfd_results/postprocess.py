import tempfile
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import structlog

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.archive import ArchiveRefusedError, extract_result
from neural_delta.cfd_results.case_output import CaseOutput, read_case_output
from neural_delta.cfd_results.comparison import (
    IncomparableRunsError,
    RunResult,
    compare_meshes,
    compare_modes,
    render_mesh_comparison,
    render_mode_comparison,
)
from neural_delta.cfd_results.convergence import ConvergenceReport, check_convergence, render_convergence_report
from neural_delta.cfd_results.registration import (
    RESULT_ARCHIVE_NAME,
    RegistrationError,
    record_cfd_run,
    register_result,
    require_https_url,
    require_inside_data_directory,
)
from neural_delta.cfd_results.text_table import MalformedOutputError
from neural_delta.platform.data_manifest import manifest_sha256
from neural_delta.platform.experiments import IncompleteRecordError

logger: structlog.typing.FilteringBoundLogger = structlog.get_logger()


class InvalidResultError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"CFD result refused: {reason}")
        self.reason = reason


@dataclass(frozen=True, slots=True)
class PostprocessOutcome:
    text: str
    passed: bool
    run_ids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class LoadedRun:
    archive: Path
    output: CaseOutput
    report: ConvergenceReport

    @property
    def result(self) -> RunResult:
        return RunResult(meta=self.output.meta, report=self.report)


def postprocess(
    directories: Sequence[Path],
    *,
    bucket_url: str,
    data_dir: Path,
    tracking_uri: str,
    code_commit: str | None,
    code_dirty: bool | None,
    environment: Mapping[str, str],
) -> PostprocessOutcome:
    _require_known_commit(code_commit, code_dirty)
    try:
        require_https_url(bucket_url)
        runs = [_load(directory, data_dir) for directory in directories]
    except RegistrationError as error:
        raise InvalidResultError(error.reason) from None
    _refuse_repeated(runs)
    text, passed = _evaluate(runs)
    run_ids: list[str] = []
    for run in runs:
        entry = register_result(data_dir, run.archive, bucket_url, run.output.meta)
        run_id = record_cfd_run(
            tracking_uri=tracking_uri,
            data_dir=data_dir,
            output=run.output,
            report=run.report,
            code_commit=code_commit,
            code_dirty=code_dirty,
            manifest_sha256=manifest_sha256(data_dir),
            result_sha256=entry.sha256,
            environment=environment,
        )
        run_ids.append(run_id)
        logger.info("cfd_result_recorded", run_id=run_id, mode=run.output.meta.mode.value, mesh=run.output.meta.mesh)
    return PostprocessOutcome(text=text, passed=passed, run_ids=tuple(run_ids))


def _require_known_commit(code_commit: str | None, code_dirty: bool | None) -> None:
    missing = tuple(name for name, value in (("git_commit", code_commit), ("git_dirty", code_dirty)) if value is None)
    if missing:
        raise IncompleteRecordError(missing)


def _load(directory: Path, data_dir: Path) -> LoadedRun:
    archive = directory / RESULT_ARCHIVE_NAME
    if not archive.is_file():
        raise InvalidResultError(f"{directory.name} has no {RESULT_ARCHIVE_NAME}")
    require_inside_data_directory(data_dir, archive)
    try:
        with tempfile.TemporaryDirectory() as extracted:
            output = read_case_output(extract_result(archive, Path(extracted)))
    except (ArchiveRefusedError, MalformedOutputError) as error:
        raise InvalidResultError(f"{directory.name}: {error}") from None
    return LoadedRun(archive=archive, output=output, report=check_convergence(output))


def _refuse_repeated(runs: Sequence[LoadedRun]) -> None:
    seen: set[tuple[str, AeroMode, str]] = set()
    for run in runs:
        meta = run.output.meta
        key = (meta.geometry_version, meta.mode, meta.mesh)
        if key in seen:
            raise InvalidResultError(f"{meta.mode.value} on mesh {meta.mesh} of geometry {key[0]} was given twice")
        seen.add(key)


def _evaluate(runs: Sequence[LoadedRun]) -> tuple[str, bool]:
    sections = [render_convergence_report(run.output.meta, run.report) for run in runs]
    passed = all(run.report.converged for run in runs)
    for mode in AeroMode:
        by_cells = sorted(
            (run for run in runs if run.output.meta.mode is mode), key=lambda run: run.output.meta.mesh_cell_count
        )
        section, mesh_passed = _mesh_section(mode, by_cells)
        sections.append(section)
        passed = passed and mesh_passed
    section, mode_passed = _mode_section(_runs_of_the_mode_comparison(runs))
    return "\n".join([*sections, section]), passed and mode_passed


def _runs_of_the_mode_comparison(runs: Sequence[LoadedRun]) -> dict[AeroMode, LoadedRun]:
    by_mode = {mode: [run for run in runs if run.output.meta.mode is mode] for mode in AeroMode}
    shared_mesh_pairs = [
        (corner, straight)
        for corner in by_mode[AeroMode.CORNER_MODE]
        for straight in by_mode[AeroMode.STRAIGHT_MODE]
        if corner.output.meta.mesh == straight.output.meta.mesh
    ]
    if shared_mesh_pairs:
        corner, straight = max(shared_mesh_pairs, key=lambda pair: pair[0].output.meta.mesh_cell_count)
        return {AeroMode.CORNER_MODE: corner, AeroMode.STRAIGHT_MODE: straight}
    return {
        mode: max(mode_runs, key=lambda run: run.output.meta.mesh_cell_count)
        for mode, mode_runs in by_mode.items()
        if mode_runs
    }


def _mesh_section(mode: AeroMode, by_cells: Sequence[LoadedRun]) -> tuple[str, bool]:
    if len(by_cells) < 2:
        return f"Mesh comparison, {mode.value}: not evaluated, it needs a second run on a finer mesh\n", True
    try:
        comparison = compare_meshes(by_cells[-2].result, by_cells[-1].result)
    except IncomparableRunsError as error:
        return f"Mesh comparison, {mode.value}: {error}\n", False
    return render_mesh_comparison(comparison), comparison.passed


def _mode_section(finest: Mapping[AeroMode, LoadedRun]) -> tuple[str, bool]:
    if len(finest) < len(AeroMode):
        return "Mode comparison: not evaluated, it needs a run of each mode\n", True
    try:
        comparison = compare_modes(finest[AeroMode.CORNER_MODE].result, finest[AeroMode.STRAIGHT_MODE].result)
    except IncomparableRunsError as error:
        return f"Mode comparison: {error}\n", False
    return render_mode_comparison(comparison), comparison.passed
