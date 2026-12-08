from dataclasses import replace
from pathlib import Path

import pytest
from mlflow import MlflowClient

from neural_delta.platform.experiments import (
    ExperimentRecord,
    IncompleteRecordError,
    ensure_complete,
    experiment_run,
)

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
