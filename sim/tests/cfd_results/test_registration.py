import hashlib
from pathlib import Path

import pytest
from cfd_cases import CONVERGED_ITERATIONS, pack, write_case
from mlflow import MlflowClient

from neural_delta.cfd_results.case_output import CaseOutput, read_case_output
from neural_delta.cfd_results.convergence import check_convergence
from neural_delta.cfd_results.registration import RegistrationError, record_cfd_run, register_result
from neural_delta.platform.data_manifest import load_manifest, manifest_sha256
from neural_delta.platform.experiments import IncompleteRecordError

BUCKET_URL = "https://example-results.s3.us-east-1.amazonaws.com"
ENVIRONMENT = {"python": "3.14"}


def downloaded_result(data_dir: Path, *, case_commit: str | None = "a" * 40) -> tuple[Path, CaseOutput]:
    case = write_case(
        data_dir.parent / "case", drag=0.90, lift=-2.20, iterations=CONVERGED_ITERATIONS, case_commit=case_commit
    )
    folder = data_dir / "cfd" / "1.0.2" / "CORNER_MODE" / "medium"
    folder.mkdir(parents=True)
    return pack(case, folder / "result.tar.gz"), read_case_output(case)


def test_the_raw_archive_is_registered_with_its_hash_and_the_url_of_the_object(data_dir: Path) -> None:
    archive, output = downloaded_result(data_dir)

    entry = register_result(data_dir, archive, BUCKET_URL, output.meta)

    assert entry.path == "cfd/1.0.2/CORNER_MODE/medium/result.tar.gz"
    assert entry.url == f"{BUCKET_URL}/results/1.0.2/CORNER_MODE/medium/result.tar.gz"
    assert entry.sha256 == hashlib.sha256(archive.read_bytes()).hexdigest()
    assert "v2606" in entry.source
    assert load_manifest(data_dir).files == (entry,)


def test_a_trailing_slash_in_the_bucket_url_does_not_double_the_separator(data_dir: Path) -> None:
    archive, output = downloaded_result(data_dir)

    entry = register_result(data_dir, archive, BUCKET_URL + "/", output.meta)

    assert entry.url == f"{BUCKET_URL}/results/1.0.2/CORNER_MODE/medium/result.tar.gz"


def test_registering_the_same_archive_twice_keeps_one_entry_and_the_same_manifest_hash(data_dir: Path) -> None:
    archive, output = downloaded_result(data_dir)
    register_result(data_dir, archive, BUCKET_URL, output.meta)
    first = manifest_sha256(data_dir)

    register_result(data_dir, archive, BUCKET_URL, output.meta)

    assert len(load_manifest(data_dir).files) == 1
    assert manifest_sha256(data_dir) == first


def test_registering_changes_the_manifest_hash(data_dir: Path) -> None:
    archive, output = downloaded_result(data_dir)
    before = manifest_sha256(data_dir)

    register_result(data_dir, archive, BUCKET_URL, output.meta)

    assert manifest_sha256(data_dir) != before


def test_an_archive_outside_the_data_directory_is_refused(data_dir: Path, tmp_path: Path) -> None:
    _, output = downloaded_result(data_dir)
    outside = pack(tmp_path / "case", tmp_path / "result.tar.gz")

    with pytest.raises(RegistrationError, match="data directory"):
        register_result(data_dir, outside, BUCKET_URL, output.meta)


@pytest.mark.parametrize("url", ["http://bucket.example", "ftp://bucket.example", "bucket.example", ""])
def test_a_bucket_url_that_is_not_https_is_refused(data_dir: Path, url: str) -> None:
    archive, output = downloaded_result(data_dir)

    with pytest.raises(RegistrationError, match="https"):
        register_result(data_dir, archive, url, output.meta)

    assert not (data_dir / "manifest.json").exists()


@pytest.mark.integration
def test_the_cfd_run_is_recorded_with_the_fields_of_the_acceptance_criterion(data_dir: Path) -> None:
    _, output = downloaded_result(data_dir)
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"

    run_id = record_cfd_run(
        tracking_uri=tracking_uri,
        data_dir=data_dir,
        output=output,
        report=check_convergence(output),
        code_commit="b" * 40,
        code_dirty=False,
        manifest_sha256="c" * 64,
        result_sha256="e" * 64,
        environment=ENVIRONMENT,
    )

    stored = MlflowClient(tracking_uri=tracking_uri).get_run(run_id)
    assert stored.info.status == "FINISHED"
    assert stored.data.params["seed"] == "none"
    assert stored.data.params["mesh.surface_levels"] == "4,5"
    assert stored.data.params["reference_speed"] == "70.0"
    tags = stored.data.tags
    assert tags["nd.geometry_version"] == "1.0.2"
    assert tags["nd.regulation_edition"] == "2026-C-Iss21"
    assert tags["nd.aero.mode"] == "CORNER_MODE"
    assert tags["nd.cfd.mesh"] == "medium"
    assert tags["nd.cfd.mesh_cell_count"] == "1000000"
    assert tags["nd.cfd.openfoam_version"] == "v2606"
    assert tags["nd.cfd.case_git_commit"] == "a" * 40
    assert tags["nd.git_commit"] == "b" * 40
    assert tags["nd.data_manifest_sha256"] == "c" * 64
    assert tags["nd.cfd.result_sha256"] == "e" * 64
    assert stored.data.metrics["drag_coefficient"] == pytest.approx(0.90)
    assert stored.data.metrics["lift_coefficient"] == pytest.approx(-2.20)
    assert stored.data.metrics["converged"] == 1.0


@pytest.mark.integration
def test_a_case_without_a_commit_leaves_the_case_commit_tag_out_and_keeps_the_code_commit(data_dir: Path) -> None:
    _, output = downloaded_result(data_dir, case_commit=None)
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"

    run_id = record_cfd_run(
        tracking_uri=tracking_uri,
        data_dir=data_dir,
        output=output,
        report=check_convergence(output),
        code_commit="b" * 40,
        code_dirty=True,
        manifest_sha256="c" * 64,
        result_sha256="e" * 64,
        environment=ENVIRONMENT,
    )

    tags = MlflowClient(tracking_uri=tracking_uri).get_run(run_id).data.tags
    assert "nd.cfd.case_git_commit" not in tags
    assert tags["nd.git_commit"] == "b" * 40
    assert tags["nd.git_dirty"] == "true"


@pytest.mark.integration
def test_a_run_that_did_not_converge_is_recorded_as_not_converged(data_dir: Path) -> None:
    case = write_case(data_dir.parent / "short", drag=0.90, lift=-2.20, iterations=300)
    output = read_case_output(case)
    tracking_uri = f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}"

    run_id = record_cfd_run(
        tracking_uri=tracking_uri,
        data_dir=data_dir,
        output=output,
        report=check_convergence(output),
        code_commit="b" * 40,
        code_dirty=False,
        manifest_sha256="c" * 64,
        result_sha256="e" * 64,
        environment=ENVIRONMENT,
    )

    assert MlflowClient(tracking_uri=tracking_uri).get_run(run_id).data.metrics["converged"] == 0.0


def test_a_run_without_the_code_commit_is_refused_and_creates_nothing(data_dir: Path) -> None:
    _, output = downloaded_result(data_dir)

    with pytest.raises(IncompleteRecordError, match="git_commit"):
        record_cfd_run(
            tracking_uri=f"sqlite:///{(data_dir / 'mlflow.db').as_posix()}",
            data_dir=data_dir / "elsewhere",
            output=output,
            report=check_convergence(output),
            code_commit=None,
            code_dirty=None,
            manifest_sha256="c" * 64,
            result_sha256="e" * 64,
            environment=ENVIRONMENT,
        )

    assert not (data_dir / "mlflow.db").exists()
