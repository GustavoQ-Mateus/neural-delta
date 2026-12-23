import os
from collections.abc import Generator, Mapping
from contextlib import contextmanager
from dataclasses import dataclass, field, fields
from enum import StrEnum
from pathlib import Path
from typing import Final, Literal

import structlog

os.environ["MLFLOW_CONFIGURE_LOGGING"] = "false"
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"

from mlflow import MlflowClient
from mlflow.entities import LifecycleStage

from neural_delta.platform.regulation import REGULATION_EDITION

PHYSICS_MODEL_VERSION = "none"
ARTIFACTS_DIRECTORY = Path("mlflow") / "artifacts"
NO_SEED: Final = "none"
OPTIONAL_FIELDS = frozenset({"geometry_version", "extra_tags"})
ENVIRONMENT_TAG_PREFIX = "nd.env."
RESERVED_TAGS = frozenset(
    {
        "nd.git_commit",
        "nd.git_dirty",
        "nd.data_manifest_sha256",
        "nd.regulation_edition",
        "nd.physics_model_version",
        "nd.geometry_version",
    }
)
logger: structlog.typing.FilteringBoundLogger = structlog.get_logger()


class RunKind(StrEnum):
    SEEDED = "seeded"
    CFD = "cfd"
    ANALYSIS = "analysis"


UNSEEDED_KINDS = frozenset({RunKind.CFD, RunKind.ANALYSIS})


@dataclass(frozen=True, slots=True)
class ExperimentRecord:
    seed: int | Literal["none"] | None
    hyperparameters: Mapping[str, int | float | str]
    git_commit: str | None
    git_dirty: bool | None
    data_manifest_sha256: str | None
    environment: Mapping[str, str]
    regulation_edition: str | None = REGULATION_EDITION
    physics_model_version: str | None = PHYSICS_MODEL_VERSION
    geometry_version: str | None = None
    kind: RunKind = RunKind.SEEDED
    extra_tags: Mapping[str, str] = field(default_factory=dict[str, str])


class IncompleteRecordError(Exception):
    def __init__(self, missing_fields: tuple[str, ...]) -> None:
        super().__init__(f"experiment run refused, missing required fields: {', '.join(missing_fields)}")
        self.missing_fields = missing_fields


class SeedNotAllowedError(Exception):
    def __init__(self, kind: RunKind) -> None:
        super().__init__(f"experiment run refused, a {kind.value} run needs an integer seed, not '{NO_SEED}'")
        self.kind = kind


class ReservedTagError(Exception):
    def __init__(self, names: tuple[str, ...]) -> None:
        super().__init__(f"experiment run refused, reserved tags in extra_tags: {', '.join(names)}")
        self.names = names


class DeletedExperimentError(Exception):
    def __init__(self, experiment_name: str) -> None:
        super().__init__(f"experiment run refused, experiment is deleted: {experiment_name}")
        self.experiment_name = experiment_name


@dataclass(frozen=True, slots=True)
class ActiveRun:
    run_id: str
    client: MlflowClient

    def log_metric(self, name: str, value: float) -> None:
        self.client.log_metric(self.run_id, name, value)

    def log_text(self, file_name: str, text: str) -> None:
        self.client.log_text(self.run_id, text, file_name)


def ensure_complete(record: ExperimentRecord) -> None:
    missing_fields = tuple(
        field.name
        for field in fields(record)
        if field.name not in OPTIONAL_FIELDS and getattr(record, field.name) in (None, "", {})
    )
    if missing_fields:
        raise IncompleteRecordError(missing_fields)
    if record.seed == NO_SEED and record.kind not in UNSEEDED_KINDS:
        raise SeedNotAllowedError(record.kind)
    reserved = tuple(
        name for name in record.extra_tags if name in RESERVED_TAGS or name.startswith(ENVIRONMENT_TAG_PREFIX)
    )
    if reserved:
        raise ReservedTagError(reserved)


@contextmanager
def experiment_run(
    *,
    tracking_uri: str,
    data_dir: Path,
    experiment_name: str,
    record: ExperimentRecord,
) -> Generator[ActiveRun]:
    ensure_complete(record)
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment_id = _find_or_create_experiment(client, experiment_name, data_dir)
    run_id = client.create_run(experiment_id, tags=_tags(record)).info.run_id
    with structlog.contextvars.bound_contextvars(run_id=run_id):
        try:
            for name, value in {"seed": record.seed, **record.hyperparameters}.items():
                client.log_param(run_id, name, value)
            yield ActiveRun(run_id=run_id, client=client)
        except BaseException:
            _terminate_as_failed(client, run_id)
            raise
        else:
            client.set_terminated(run_id, "FINISHED")


def find_latest_run_id(tracking_uri: str, experiment_name: str, tags: Mapping[str, str]) -> str | None:
    if any("'" in text or '"' in text for pair in tags.items() for text in pair):
        raise ValueError("tag names and values must not contain a quote")
    client = MlflowClient(tracking_uri=tracking_uri)
    experiment = client.get_experiment_by_name(experiment_name)
    if experiment is None or experiment.lifecycle_stage != LifecycleStage.ACTIVE:
        return None
    conditions = [f"tags.\"{name}\" = '{value}'" for name, value in tags.items()]
    runs = client.search_runs(
        [experiment.experiment_id],
        filter_string=" and ".join([*conditions, "attributes.status = 'FINISHED'"]),
        order_by=["attributes.start_time DESC"],
        max_results=1,
    )
    return runs[0].info.run_id if runs else None


def _terminate_as_failed(client: MlflowClient, run_id: str) -> None:
    try:
        client.set_terminated(run_id, "FAILED")
    except Exception:
        logger.exception("run_termination_failed")


def _find_or_create_experiment(client: MlflowClient, name: str, data_dir: Path) -> str:
    existing = client.get_experiment_by_name(name)
    if not existing:
        artifact_location = (data_dir / ARTIFACTS_DIRECTORY).resolve().as_uri()
        return client.create_experiment(name, artifact_location=artifact_location)
    if existing.lifecycle_stage != LifecycleStage.ACTIVE:
        raise DeletedExperimentError(name)
    return existing.experiment_id


def _tags(record: ExperimentRecord) -> dict[str, str]:
    tags = {
        "nd.git_commit": str(record.git_commit),
        "nd.git_dirty": str(record.git_dirty).lower(),
        "nd.data_manifest_sha256": str(record.data_manifest_sha256),
        "nd.regulation_edition": str(record.regulation_edition),
        "nd.physics_model_version": str(record.physics_model_version),
        **{f"{ENVIRONMENT_TAG_PREFIX}{name}": version for name, version in record.environment.items()},
        **record.extra_tags,
    }
    if record.geometry_version:
        tags["nd.geometry_version"] = record.geometry_version
    return tags
