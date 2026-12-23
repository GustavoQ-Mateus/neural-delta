import sys
from datetime import UTC, datetime
from enum import IntEnum, StrEnum
from pathlib import Path
from typing import Annotated

import structlog
import typer

from neural_delta.cli.smoke import SAMPLE_COUNT, smoke_metrics
from neural_delta.platform.config import InvalidSettingsError, LogLevel, Settings, load_settings
from neural_delta.platform.data_manifest import InvalidManifestError, manifest_sha256
from neural_delta.platform.logs import configure_logging
from neural_delta.platform.provenance import environment_versions, git_commit, git_dirty

SMOKE_EXPERIMENT_NAME = "smoke"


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
        logger.error("reference_lap_refused", reason=error.reason)
        raise typer.Exit(ExitCode.RESULT_INVALID) from None
    except InvalidManifestError as error:
        logger.error("manifest_invalid", problems=list(error.problems))
        raise typer.Exit(ExitCode.RUN_REJECTED) from None
    logger.info("data_ready", dataset=dataset.value, data_manifest_sha256=manifest_sha256(settings.data_dir))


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
