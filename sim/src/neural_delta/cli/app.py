import sys
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import TYPE_CHECKING, Annotated, Any

import structlog
import typer

from neural_delta.cli.smoke import SAMPLE_COUNT, smoke_metrics
from neural_delta.platform.config import InvalidSettingsError, LogLevel, Settings, load_settings
from neural_delta.platform.data_manifest import InvalidManifestError, manifest_sha256
from neural_delta.platform.logs import configure_logging
from neural_delta.platform.provenance import environment_versions, git_commit, git_dirty, repository_root

if TYPE_CHECKING:
    from neural_delta.telemetry.reference_lap import ReferenceLap

SMOKE_EXPERIMENT_NAME = "smoke"
TRACK_FILE = Path("web") / "public" / "track" / "lap.json"
SESSION_FILE_NAME = "session.json"
SCENE_FILE = Path("web") / "public" / "aero" / "scene.json"


class ExitCode(IntEnum):
    UNEXPECTED_ERROR = 1
    USAGE_ERROR = 2
    CONFIG_INVALID = 3
    RUN_REJECTED = 4
    RESULT_INVALID = 5
    CRITERIA_FAILED = 6
    DOWNLOAD_FAILED = 7


class Dataset(StrEnum):
    INTERLAGOS_2026 = "interlagos-2026"


@dataclass(frozen=True, slots=True)
class Provenance:
    data_manifest_sha256: str
    generator_commit: str
    generated_at: datetime


logger: structlog.typing.FilteringBoundLogger = structlog.get_logger()
app = typer.Typer(add_completion=False, no_args_is_help=True, pretty_exceptions_enable=False)
experiment_app = typer.Typer(no_args_is_help=True)
app.add_typer(experiment_app, name="experiment")
geometry_app = typer.Typer(no_args_is_help=True)
app.add_typer(geometry_app, name="geometry")
aero_app = typer.Typer(no_args_is_help=True)
app.add_typer(aero_app, name="aero")
data_app = typer.Typer(no_args_is_help=True)
app.add_typer(data_app, name="data")
track_app = typer.Typer(no_args_is_help=True)
app.add_typer(track_app, name="track")


def main() -> None:
    configure_logging(LogLevel.INFO)
    try:
        app()
    except Exception:
        logger.exception("command_failed")
        sys.exit(ExitCode.UNEXPECTED_ERROR)


@experiment_app.command()
def smoke(seed: Annotated[int, typer.Option(min=0)]) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.platform.experiments import (
        DeletedExperimentError,
        ExperimentRecord,
        IncompleteRecordError,
        experiment_run,
    )

    working_directory = Path.cwd()
    record = ExperimentRecord(
        seed=seed,
        hyperparameters={"sample_count": SAMPLE_COUNT},
        git_commit=git_commit(working_directory),
        git_dirty=git_dirty(working_directory),
        data_manifest_sha256=_hash_manifest_or_exit(settings.data_dir),
        environment=environment_versions(),
    )
    try:
        with experiment_run(
            tracking_uri=settings.mlflow_tracking_uri,
            data_dir=settings.data_dir,
            experiment_name=SMOKE_EXPERIMENT_NAME,
            record=record,
        ) as run:
            logger.info("run_started", experiment=SMOKE_EXPERIMENT_NAME, seed=seed)
            metrics = smoke_metrics(seed, SAMPLE_COUNT)
            for name, value in metrics.items():
                run.log_metric(name, value)
            logger.info("run_finished", metrics=metrics)
    except IncompleteRecordError as error:
        logger.error("run_rejected", missing_fields=list(error.missing_fields))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except DeletedExperimentError as error:
        logger.error("experiment_deleted", experiment=error.experiment_name)
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    typer.echo(run.run_id)


@geometry_app.command()
def build() -> None:
    settings = _load_settings_or_exit()

    from neural_delta.geometry.export import build_geometry, load_geometry

    directory = build_geometry(settings.data_dir)
    description = load_geometry(directory)
    logger.info(
        "geometry_built",
        geometry_version=description.geometry_version,
        reference_area=description.reference_area,
        directory=str(directory),
    )
    typer.echo(directory)


@aero_app.command()
def postprocess(
    directories: Annotated[list[Path], typer.Argument(exists=True, file_okay=False, resolve_path=True)],
    bucket_url: Annotated[str, typer.Option()],
    report: Annotated[Path | None, typer.Option()] = None,
) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.cfd_results.postprocess import InvalidResultError
    from neural_delta.cfd_results.postprocess import postprocess as process_results
    from neural_delta.platform.experiments import DeletedExperimentError, IncompleteRecordError

    working_directory = Path.cwd()
    try:
        outcome = process_results(
            directories,
            bucket_url=bucket_url,
            data_dir=settings.data_dir,
            tracking_uri=settings.mlflow_tracking_uri,
            code_commit=git_commit(working_directory),
            code_dirty=git_dirty(working_directory),
            environment=environment_versions(),
        )
    except InvalidResultError as error:
        logger.error("result_invalid", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except IncompleteRecordError as error:
        logger.error("run_rejected", missing_fields=list(error.missing_fields))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except DeletedExperimentError as error:
        logger.error("experiment_deleted", experiment=error.experiment_name)
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    typer.echo(outcome.text, nl=False)
    if report is not None:
        report.write_text(outcome.text, encoding="utf-8")
    if not outcome.passed:
        raise typer.Exit(ExitCode.CRITERIA_FAILED)


@aero_app.command()
def scene(
    directories: Annotated[list[Path], typer.Argument(exists=True, file_okay=False, resolve_path=True)],
    output: Annotated[Path, typer.Option(resolve_path=True)],
) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.cfd_results.scene_export import SceneExportError, export_scene

    working_directory = Path.cwd()
    commit = git_commit(working_directory)
    if commit is None:
        logger.error("run_rejected", missing_fields=["git_commit"])
        raise typer.Exit(ExitCode.RUN_REJECTED)
    if git_dirty(working_directory):
        logger.warning("scene_generated_from_a_dirty_tree", git_commit=commit)
    try:
        exported = export_scene(
            directories,
            output=output,
            data_dir=settings.data_dir,
            tracking_uri=settings.mlflow_tracking_uri,
            generator_commit=commit,
            generated_at=datetime.now(UTC),
        )
    except SceneExportError as error:
        logger.error("scene_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    logger.info(
        "scene_exported",
        directory=str(exported.directory),
        sizes=dict(exported.sizes),
        total_bytes=sum(exported.sizes.values()),
        maximum_pressure_distance=exported.maximum_pressure_distance,
    )
    typer.echo(exported.directory)


@aero_app.command()
def demand(
    scene: Annotated[Path | None, typer.Option(resolve_path=True)] = None,
    report: Annotated[Path | None, typer.Option(resolve_path=True)] = None,
) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.aero.demand import AeroDemandError
    from neural_delta.cli.aero_demand import (
        SceneFileError,
        air_density_of,
        demand_of,
        read_scene,
        record_demand,
        report_text,
    )
    from neural_delta.platform.experiments import DeletedExperimentError, IncompleteRecordError

    working_directory = Path.cwd()
    source = scene or _in_repository(working_directory, SCENE_FILE)
    lap = _load_reference_lap_or_exit(settings.data_dir)
    try:
        car = read_scene(source, air_density_of(lap))
        result = demand_of(lap, car)
        text = report_text(result, lap, car)
        run_id = record_demand(
            tracking_uri=settings.mlflow_tracking_uri,
            data_dir=settings.data_dir,
            demand=result,
            text=text,
            lap=lap,
            car=car,
            git_commit=git_commit(working_directory),
            git_dirty=git_dirty(working_directory),
            manifest_sha256=_hash_manifest_or_exit(settings.data_dir),
            environment=environment_versions(),
        )
    except SceneFileError as error:
        logger.error("scene_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except AeroDemandError as error:
        logger.error("aero_demand_refused", reason=str(error))
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except IncompleteRecordError as error:
        logger.error("run_rejected", missing_fields=list(error.missing_fields))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except DeletedExperimentError as error:
        logger.error("experiment_deleted", experiment=error.experiment_name)
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    logger.info("aero_demand_recorded", run_id=run_id, corners=len(result.corners))
    typer.echo(text, nl=False)
    if report is not None:
        report.write_text(text, encoding="utf-8")


@data_app.command()
def fetch(dataset: Dataset, force: Annotated[bool, typer.Option("--force")] = False) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.telemetry import sources
    from neural_delta.telemetry.download import Downloader, DownloadError, DownloadPolicy, origin_of
    from neural_delta.telemetry.fetch import AlteredFileError, fetch_event
    from neural_delta.telemetry.selection import SelectionError

    endpoints = sources.DEFAULT_ENDPOINTS
    origins = frozenset({origin_of(endpoints.racetrack), origin_of(endpoints.openf1)})
    try:
        fetch_event(
            settings.data_dir,
            sources.INTERLAGOS_2026,
            endpoints=endpoints,
            downloader=Downloader(DownloadPolicy(allowed_origins=origins)),
            force=force,
        )
    except DownloadError as error:
        logger.error("download_failed", code=error.code, file=error.file, detail=error.detail)
        raise typer.Exit(ExitCode.DOWNLOAD_FAILED) from None
    except AlteredFileError as error:
        logger.error("file_altered", path=str(error.path), hint="restore the file or download again with --force")
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except SelectionError as error:
        logger.error("lap_selection_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    logger.info("data_ready", dataset=dataset.value, data_manifest_sha256=manifest_sha256(settings.data_dir))


@track_app.command()
def export(output: Annotated[Path | None, typer.Option(resolve_path=True)] = None) -> None:
    settings = _load_settings_or_exit()

    from neural_delta.telemetry.export import ExportError, track_lap_document, write_document

    working_directory = Path.cwd()
    commit = git_commit(working_directory)
    if commit is None:
        logger.error("run_rejected", missing_fields=["git_commit"])
        raise typer.Exit(ExitCode.RUN_REJECTED)
    if git_dirty(working_directory):
        logger.warning("track_generated_from_a_dirty_tree", git_commit=commit)
    target = output or _in_repository(working_directory, TRACK_FILE)
    if target.name.lower() == SESSION_FILE_NAME:
        logger.error("track_export_refused", reason="--output has the name of the session file")
        raise typer.Exit(ExitCode.RUN_REJECTED)
    lap = _load_reference_lap_or_exit(settings.data_dir)
    _log_reference_lap(lap)
    provenance = Provenance(_hash_manifest_or_exit(settings.data_dir), commit, datetime.now(UTC))
    try:
        document = track_lap_document(
            lap,
            data_manifest_sha256=provenance.data_manifest_sha256,
            generator_commit=provenance.generator_commit,
            generated_at=provenance.generated_at,
        )
    except ExportError as error:
        logger.error("track_export_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    session_document, session_failure = _session_document(settings.data_dir, lap, provenance)
    session_target = target.with_name(SESSION_FILE_NAME)
    session_target.unlink(missing_ok=True)
    try:
        size = write_document(document, target)
    except ExportError as error:
        logger.error("track_export_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    logger.info("track_exported", path=str(target), bytes=size, samples=len(document["lap"]["samples"]))
    typer.echo(target)
    if session_document is not None:
        session_failure = _write_session(session_document, session_target)
    if session_failure is not None:
        raise typer.Exit(session_failure)


def _session_document(
    data_dir: Path,
    lap: ReferenceLap,
    provenance: Provenance,
) -> tuple[dict[str, Any] | None, ExitCode | None]:
    from neural_delta.telemetry import sources
    from neural_delta.telemetry.comparison import sector_line_errors
    from neural_delta.telemetry.export import ExportError, session_laps_document
    from neural_delta.telemetry.fetch import AlteredFileError
    from neural_delta.telemetry.openf1 import MalformedDataError
    from neural_delta.telemetry.selection import SelectionError
    from neural_delta.telemetry.session import load_session
    from neural_delta.telemetry.timed_lap import LapRefusedError

    try:
        session = load_session(data_dir, sources.INTERLAGOS_2026, lap)
        document = session_laps_document(
            lap,
            session,
            data_manifest_sha256=provenance.data_manifest_sha256,
            generator_commit=provenance.generator_commit,
            generated_at=provenance.generated_at,
        )
    except LapRefusedError as error:
        logger.error("session_export_refused", code=error.code, reason=error.reason)
        return None, ExitCode.RUN_REJECTED if error.code == "missing_data" else ExitCode.RESULT_INVALID
    except AlteredFileError as error:
        logger.error("session_export_refused", code="altered_file", reason=str(error))
        return None, ExitCode.RUN_REJECTED
    except SelectionError as error:
        logger.error("session_export_refused", code="selection", reason=error.reason)
        return None, ExitCode.RESULT_INVALID
    except MalformedDataError as error:
        logger.error("session_export_refused", code="malformed_data", reason=str(error))
        return None, ExitCode.RESULT_INVALID
    except ExportError as error:
        logger.error("session_export_refused", code="contract", reason=error.reason)
        return None, ExitCode.RESULT_INVALID
    for other in session.comparisons:
        logger.info(
            "comparison_lap_aligned",
            lap=other.letter,
            median_offset=round(other.alignment.median_offset, 2),
            offset_percentile_95=round(other.alignment.offset_percentile_95, 2),
            outside_fraction=round(other.alignment.outside_fraction, 3),
            start_instant=round(other.start_instant, 3),
            start_disagreement=round(other.start_disagreement, 3),
            positions_not_advancing=other.positions_not_advancing,
            sector_line_errors=[round(error, 3) for error in sector_line_errors(lap, other)],
        )
    return document, None


def _write_session(document: dict[str, Any], target: Path) -> ExitCode | None:
    from neural_delta.telemetry.export import MAXIMUM_SESSION_FILE_BYTES, ExportError, write_document

    try:
        size = write_document(document, target, MAXIMUM_SESSION_FILE_BYTES)
    except ExportError as error:
        logger.error("session_export_refused", code="contract", reason=error.reason)
        return ExitCode.RESULT_INVALID
    logger.info("session_exported", path=str(target), bytes=size, laps=len(document["drivers"]))
    typer.echo(target)
    return None


def _in_repository(working_directory: Path, relative: Path) -> Path:
    root = repository_root(working_directory)
    if root is None:
        logger.error("run_rejected", missing_fields=["repository_root"])
        raise typer.Exit(ExitCode.RUN_REJECTED)
    return root / relative


def _load_reference_lap_or_exit(data_dir: Path) -> ReferenceLap:
    from neural_delta.telemetry import sources
    from neural_delta.telemetry.fetch import AlteredFileError
    from neural_delta.telemetry.openf1 import MalformedDataError
    from neural_delta.telemetry.reference_lap import load_reference_lap
    from neural_delta.telemetry.selection import SelectionError
    from neural_delta.telemetry.timed_lap import LapRefusedError

    try:
        return load_reference_lap(data_dir, sources.INTERLAGOS_2026)
    except LapRefusedError as error:
        logger.error("reference_lap_refused", code=error.code, reason=error.reason)
        code = ExitCode.RUN_REJECTED if error.code == "missing_data" else ExitCode.RESULT_INVALID
        raise typer.Exit(code) from None
    except SelectionError as error:
        logger.error("reference_lap_refused", code="selection", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except MalformedDataError as error:
        logger.error("data_malformed", problems=list(error.problems))
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except AlteredFileError as error:
        logger.error("file_altered", path=str(error.path), hint="restore the file or download again with --force")
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None


def _log_reference_lap(lap: ReferenceLap) -> None:
    track, check, quality = lap.track, lap.distance_check, lap.alignment
    logger.info(
        "track_built",
        length=round(track.length, 1),
        largest_step=round(track.largest_step, 2),
        boundary_crossings=track.boundary_crossings(),
        narrowest=round(float(track.track_width.min()), 2),
        widest=round(float(track.track_width.max()), 2),
    )
    logger.info(
        "reference_lap_selected",
        session=lap.session,
        compound=lap.compound,
        lap_time=lap.lap_time,
        sector_times=list(lap.sector_times),
    )
    logger.info(
        "lap_aligned",
        median_offset=round(quality.median_offset, 2),
        offset_percentile_95=round(quality.offset_percentile_95, 2),
        outside_fraction=round(quality.outside_fraction, 3),
    )
    line_difference = check.integrated_speed / check.minimum_curvature_line - 1
    logger.info(
        "distance_checked",
        integrated_speed=round(check.integrated_speed, 1),
        centerline=round(check.centerline, 1),
        difference_to_centerline_percent=round(100 * (check.integrated_speed / check.centerline - 1), 3),
        minimum_curvature_line=round(check.minimum_curvature_line, 1),
        difference_to_minimum_curvature_line_percent=round(100 * line_difference, 3),
        closure_error=round(check.closure_error, 2),
        time_lag_seconds=check.time_lag,
        time_lag_residual=round(check.time_lag_residual, 2),
        gaps=[[round(start), round(end)] for start, end in lap.gap_distances],
    )


def _load_settings_or_exit() -> Settings:
    configure_logging(LogLevel.INFO)
    try:
        settings = load_settings()
    except InvalidSettingsError as error:
        logger.error("config_invalid", variables=list(error.variables))
        raise typer.Exit(ExitCode.CONFIG_INVALID) from None
    configure_logging(settings.log_level)
    return settings


def _hash_manifest_or_exit(data_dir: Path) -> str:
    try:
        return manifest_sha256(data_dir)
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
