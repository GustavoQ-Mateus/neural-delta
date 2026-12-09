from pathlib import Path

import pytest
from cfd_cases import write_result_folder
from mlflow import MlflowClient

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.postprocess import InvalidResultError, PostprocessOutcome, postprocess
from neural_delta.platform.data_manifest import load_manifest
from neural_delta.platform.experiments import IncompleteRecordError

BUCKET_URL = "https://example-results.s3.us-east-1.amazonaws.com"
CODE_COMMIT = "b" * 40


def run_postprocess(data_dir: Path, folders: list[Path], bucket_url: str = BUCKET_URL) -> PostprocessOutcome:
    return postprocess(
        folders,
        bucket_url=bucket_url,
        data_dir=data_dir,
        tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
        code_commit=CODE_COMMIT,
        code_dirty=False,
        environment={"python": "3.14"},
    )


@pytest.mark.integration
def test_one_converged_run_is_reported_registered_and_recorded(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    outcome = run_postprocess(data_dir, [folder])

    assert outcome.passed
    assert "Convergence report, CORNER_MODE, mesh medium" in outcome.text
    assert "not evaluated" in outcome.text
    assert len(load_manifest(data_dir).files) == 1
    assert len(outcome.run_ids) == 1
    stored = MlflowClient(tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}").get_run(outcome.run_ids[0])
    assert stored.data.params["seed"] == "none"


@pytest.mark.integration
def test_two_meshes_of_each_mode_evaluate_the_mesh_and_the_mode_criteria(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="medium", cell_count=1_000_000, drag=0.92),
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="fine", cell_count=4_000_000, drag=0.90),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, mesh="medium", cell_count=1_000_000, drag=0.72, lift=-1.62
        ),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, mesh="fine", cell_count=4_000_000, drag=0.70, lift=-1.60
        ),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert outcome.passed
    assert "Mesh comparison, CORNER_MODE" in outcome.text
    assert "Mesh comparison, STRAIGHT_MODE" in outcome.text
    assert "Mode comparison" in outcome.text
    assert len(outcome.run_ids) == 4
    assert len(load_manifest(data_dir).files) == 4


@pytest.mark.integration
def test_the_mode_comparison_uses_the_finest_mesh_of_each_mode(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="medium", cell_count=1_000_000, drag=0.50),
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="fine", cell_count=4_000_000, drag=0.90),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, mesh="fine", cell_count=4_000_000, drag=0.70, lift=-1.60
        ),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert "STRAIGHT_MODE: Cd 0.700000" in outcome.text
    assert "CORNER_MODE: Cd 0.900000" in outcome.text


@pytest.mark.integration
def test_the_mode_comparison_uses_the_finest_mesh_both_modes_have(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="standard", cell_count=2_000_000, drag=0.90),
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="fine", cell_count=4_000_000, drag=0.89),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, mesh="standard", cell_count=2_000_000, drag=0.70, lift=-1.60
        ),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert outcome.passed
    assert "Mode comparison, geometry 1.0.2, mesh standard" in outcome.text
    assert "meshes differ" not in outcome.text


@pytest.mark.integration
def test_modes_with_no_mesh_in_common_fail_the_mode_comparison_and_say_the_meshes_differ(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, mesh="standard", cell_count=2_000_000),
        write_result_folder(
            data_dir, mode=AeroMode.STRAIGHT_MODE, mesh="fine", cell_count=4_000_000, drag=0.70, lift=-1.60
        ),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert not outcome.passed
    assert "meshes differ" in outcome.text


@pytest.mark.integration
def test_a_run_that_did_not_converge_is_still_registered_but_the_outcome_fails(data_dir: Path) -> None:
    folder = write_result_folder(data_dir, iterations=300)

    outcome = run_postprocess(data_dir, [folder])

    assert not outcome.passed
    assert "NOT CONVERGED" in outcome.text
    assert len(load_manifest(data_dir).files) == 1
    assert len(outcome.run_ids) == 1


@pytest.mark.integration
def test_a_straight_mode_with_more_drag_fails_the_outcome_and_the_text_says_why(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20),
        write_result_folder(data_dir, mode=AeroMode.STRAIGHT_MODE, drag=0.95, lift=-1.60),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert not outcome.passed
    assert "drag of STRAIGHT_MODE is not below CORNER_MODE" in outcome.text


@pytest.mark.integration
def test_runs_of_different_geometry_versions_are_reported_as_not_comparable_and_fail(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, geometry_version="1.0.1"),
        write_result_folder(data_dir, mode=AeroMode.STRAIGHT_MODE, geometry_version="1.0.2", drag=0.7, lift=-1.6),
    ]

    outcome = run_postprocess(data_dir, folders)

    assert not outcome.passed
    assert "cannot be compared" in outcome.text


def test_a_folder_without_the_result_archive_is_refused_before_anything_is_registered(data_dir: Path) -> None:
    good = write_result_folder(data_dir, mesh="medium")
    empty = data_dir / "cfd" / "1.0.2" / "CORNER_MODE" / "fine"
    empty.mkdir(parents=True)

    with pytest.raises(InvalidResultError, match="result.tar.gz"):
        run_postprocess(data_dir, [good, empty])

    assert not (data_dir / "manifest.json").exists()
    assert not (data_dir / "mlflow.db").exists()


def test_two_folders_with_the_same_mode_and_mesh_are_refused(data_dir: Path) -> None:
    first = write_result_folder(data_dir, mesh="medium")
    second = data_dir / "cfd" / "copy"
    second.mkdir(parents=True)
    (second / "result.tar.gz").write_bytes((first / "result.tar.gz").read_bytes())

    with pytest.raises(InvalidResultError, match="twice"):
        run_postprocess(data_dir, [first, second])


def test_an_archive_that_is_not_a_result_is_refused_with_the_folder_named(data_dir: Path) -> None:
    folder = data_dir / "cfd" / "broken"
    folder.mkdir(parents=True)
    (folder / "result.tar.gz").write_bytes(b"not an archive")

    with pytest.raises(InvalidResultError, match="broken"):
        run_postprocess(data_dir, [folder])


def test_a_bucket_url_that_is_not_https_is_refused_before_anything_is_written(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    with pytest.raises(InvalidResultError, match="https"):
        run_postprocess(data_dir, [folder], bucket_url="http://bucket.example")

    assert not (data_dir / "manifest.json").exists()


def test_an_unknown_code_commit_is_refused_before_anything_is_registered(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    with pytest.raises(IncompleteRecordError, match="git_commit"):
        postprocess(
            [folder],
            bucket_url=BUCKET_URL,
            data_dir=data_dir,
            tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
            code_commit=None,
            code_dirty=None,
            environment={"python": "3.14"},
        )

    assert not (data_dir / "manifest.json").exists()
