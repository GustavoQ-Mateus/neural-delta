import json
from dataclasses import replace
from pathlib import Path

import pytest
from mlflow import MlflowClient
from mlflow.exceptions import MlflowException

from neural_delta.platform.config import LogLevel
from neural_delta.platform.experiments import (
    NO_SEED,
    UNSEEDED_KINDS,
    ExperimentRecord,
    IncompleteRecordError,
    ReservedTagError,
    RunKind,
    SeedNotAllowedError,
    ensure_complete,
    experiment_run,
    find_latest_run_id,
)
from neural_delta.platform.logs import configure_logging

COMPLETE_RECORD = ExperimentRecord(
    seed=0,
    hyperparameters={"sample_count": 1},
    git_commit="0" * 40,
    git_dirty=False,
    data_manifest_sha256="0" * 64,
    environment={"python": "3"},
)

MISSING_CASES = [
    ("seed", replace(COMPLETE_RECORD, seed=None)),
    ("hyperparameters", replace(COMPLETE_RECORD, hyperparameters={})),
    ("git_commit", replace(COMPLETE_RECORD, git_commit=None)),
    ("git_dirty", replace(COMPLETE_RECORD, git_dirty=None)),
    ("data_manifest_sha256", replace(COMPLETE_RECORD, data_manifest_sha256="")),
    ("environment", replace(COMPLETE_RECORD, environment={})),
    ("regulation_edition", replace(COMPLETE_RECORD, regulation_edition=None)),
    ("physics_model_version", replace(COMPLETE_RECORD, physics_model_version=None)),
]


def test_record_with_zero_seed_clean_tree_and_no_geometry_is_complete() -> None:
    ensure_complete(COMPLETE_RECORD)


@pytest.mark.parametrize(("field", "record"), MISSING_CASES, ids=[field for field, _ in MISSING_CASES])
def test_missing_required_field_refuses_the_run_and_names_it(
    field: str,
    record: ExperimentRecord,
    data_dir: Path,
) -> None:
    database = data_dir / "mlflow.db"

    with (
        pytest.raises(IncompleteRecordError, match=field) as raised,
        experiment_run(
            tracking_uri=f"sqlite:///{database.as_posix()}",
            data_dir=data_dir,
            experiment_name="smoke",
            record=record,
        ),
    ):
        pass

    assert raised.value.missing_fields == (field,)
    assert not data_dir.exists()


@pytest.mark.integration
def test_error_during_the_run_marks_it_as_failed(data_dir: Path) -> None:
    data_dir.mkdir()
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"
    run_ids: list[str] = []

    with (
        pytest.raises(ZeroDivisionError),
        experiment_run(
            tracking_uri=tracking_uri,
            data_dir=data_dir,
            experiment_name="smoke",
            record=COMPLETE_RECORD,
        ) as run,
    ):
        run_ids.append(run.run_id)
        raise ZeroDivisionError

    assert MlflowClient(tracking_uri=tracking_uri).get_run(run_ids[0]).info.status == "FAILED"


@pytest.mark.integration
def test_failure_to_terminate_is_logged_and_keeps_the_original_error(
    data_dir: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    data_dir.mkdir()
    configure_logging(LogLevel.INFO)
    run_ids: list[str] = []

    with (
        pytest.raises(ZeroDivisionError),
        experiment_run(
            tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
            data_dir=data_dir,
            experiment_name="smoke",
            record=COMPLETE_RECORD,
        ) as run,
    ):
        run_ids.append(run.run_id)
        run.client.delete_run(run.run_id)
        raise ZeroDivisionError

    lines: list[dict[str, str]] = [json.loads(line) for line in capsys.readouterr().err.splitlines()]
    (failure,) = [line for line in lines if line["event"] == "run_termination_failed"]
    assert failure["run_id"] == run_ids[0]
    assert "MlflowException" in failure["exception"]


@pytest.mark.integration
def test_failure_to_terminate_a_successful_run_is_raised(data_dir: Path) -> None:
    data_dir.mkdir()

    with (
        pytest.raises(MlflowException, match="active"),
        experiment_run(
            tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
            data_dir=data_dir,
            experiment_name="smoke",
            record=COMPLETE_RECORD,
        ) as run,
    ):
        run.client.delete_run(run.run_id)


def test_a_cfd_run_may_record_that_it_has_no_seed() -> None:
    ensure_complete(replace(COMPLETE_RECORD, seed=NO_SEED, kind=RunKind.CFD))


@pytest.mark.parametrize("kind", [kind for kind in RunKind if kind not in UNSEEDED_KINDS])
def test_a_run_that_draws_random_numbers_refuses_the_no_seed_value(kind: RunKind) -> None:
    with pytest.raises(SeedNotAllowedError, match="seed"):
        ensure_complete(replace(COMPLETE_RECORD, seed=NO_SEED, kind=kind))


@pytest.mark.parametrize("kind", list(RunKind))
def test_every_kind_of_run_accepts_an_integer_seed(kind: RunKind) -> None:
    ensure_complete(replace(COMPLETE_RECORD, seed=7, kind=kind))


def test_a_cfd_run_still_needs_the_seed_field() -> None:
    with pytest.raises(IncompleteRecordError, match="seed"):
        ensure_complete(replace(COMPLETE_RECORD, seed=None, kind=RunKind.CFD))


def test_a_refused_no_seed_run_creates_nothing(data_dir: Path) -> None:
    with (
        pytest.raises(SeedNotAllowedError),
        experiment_run(
            tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
            data_dir=data_dir,
            experiment_name="smoke",
            record=replace(COMPLETE_RECORD, seed=NO_SEED),
        ),
    ):
        pass

    assert not data_dir.exists()


@pytest.mark.integration
def test_the_no_seed_value_and_the_extra_tags_are_stored_on_the_run(data_dir: Path) -> None:
    data_dir.mkdir()
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"
    record = replace(COMPLETE_RECORD, seed=NO_SEED, kind=RunKind.CFD, extra_tags={"nd.cfd.mesh": "medium"})

    with experiment_run(tracking_uri=tracking_uri, data_dir=data_dir, experiment_name="cfd", record=record) as run:
        pass

    stored = MlflowClient(tracking_uri=tracking_uri).get_run(run.run_id)
    assert stored.data.params["seed"] == "none"
    assert stored.data.tags["nd.cfd.mesh"] == "medium"


def _record_run(tracking_uri: str, data_dir: Path, experiment_name: str, tags: dict[str, str]) -> str:
    record = replace(COMPLETE_RECORD, extra_tags=tags)
    with experiment_run(
        tracking_uri=tracking_uri, data_dir=data_dir, experiment_name=experiment_name, record=record
    ) as run:
        pass
    return run.run_id


@pytest.mark.integration
def test_the_latest_run_with_all_the_tags_is_found(data_dir: Path) -> None:
    data_dir.mkdir()
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"
    _record_run(tracking_uri, data_dir, "cfd", {"nd.aero.mode": "CORNER_MODE", "nd.cfd.mesh": "fine"})
    newest = _record_run(tracking_uri, data_dir, "cfd", {"nd.aero.mode": "CORNER_MODE", "nd.cfd.mesh": "fine"})
    _record_run(tracking_uri, data_dir, "cfd", {"nd.aero.mode": "STRAIGHT_MODE", "nd.cfd.mesh": "fine"})

    found = find_latest_run_id(tracking_uri, "cfd", {"nd.aero.mode": "CORNER_MODE", "nd.cfd.mesh": "fine"})

    assert found == newest


@pytest.mark.integration
def test_no_run_is_found_for_an_unknown_experiment_or_tag_value(data_dir: Path) -> None:
    data_dir.mkdir()
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"
    _record_run(tracking_uri, data_dir, "cfd", {"nd.cfd.mesh": "fine"})

    assert find_latest_run_id(tracking_uri, "missing", {"nd.cfd.mesh": "fine"}) is None
    assert find_latest_run_id(tracking_uri, "cfd", {"nd.cfd.mesh": "coarse"}) is None


@pytest.mark.integration
def test_a_tag_name_or_value_with_a_quote_is_refused(data_dir: Path) -> None:
    data_dir.mkdir()
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"

    with pytest.raises(ValueError, match="quote"):
        find_latest_run_id(tracking_uri, "cfd", {"nd.cfd.mesh": "fine' or '1'='1"})


@pytest.mark.parametrize("name", ["nd.git_commit", "nd.geometry_version", "nd.env.python"])
def test_an_extra_tag_with_a_reserved_name_is_refused_and_named(name: str) -> None:
    record = replace(COMPLETE_RECORD, extra_tags={name: "forged"})

    with pytest.raises(ReservedTagError, match=name):
        ensure_complete(record)


def test_analysis_without_randomness_runs_without_a_seed_and_keeps_the_other_fields_required() -> None:
    analysis = replace(COMPLETE_RECORD, seed=NO_SEED, kind=RunKind.ANALYSIS)

    ensure_complete(analysis)

    with pytest.raises(IncompleteRecordError, match="data_manifest_sha256"):
        ensure_complete(replace(analysis, data_manifest_sha256=None))
