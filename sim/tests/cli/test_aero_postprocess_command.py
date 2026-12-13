from pathlib import Path

import pytest
from cfd_cases import pack, write_case, write_result_folder
from typer.testing import CliRunner

from neural_delta.aero.mode import AeroMode
from neural_delta.cli.app import ExitCode, app
from neural_delta.platform.data_manifest import load_manifest

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("configured_environment")]

BUCKET_URL = "https://example-results.s3.us-east-1.amazonaws.com"
runner = CliRunner()


def invoke(*arguments: str | Path) -> tuple[int, str]:
    result = runner.invoke(app, ["aero", "postprocess", *(str(argument) for argument in arguments)])
    return result.exit_code, result.stdout


@pytest.mark.usefixtures("git_repository")
def test_a_converged_run_prints_the_report_registers_the_archive_and_exits_with_zero(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    exit_code, output = invoke("--bucket-url", BUCKET_URL, folder)

    assert exit_code == 0, output
    assert "Convergence report, CORNER_MODE" in output
    assert "CONVERGED" in output.splitlines()
    assert len(load_manifest(data_dir).files) == 1


@pytest.mark.usefixtures("git_repository")
def test_the_report_option_writes_the_same_text_to_a_file(data_dir: Path, tmp_path: Path) -> None:
    folder = write_result_folder(data_dir)
    report = tmp_path / "report.txt"

    exit_code, output = invoke("--bucket-url", BUCKET_URL, "--report", report, folder)

    assert exit_code == 0, output
    assert report.read_text(encoding="utf-8") == output


@pytest.mark.usefixtures("git_repository")
def test_a_failed_criterion_still_prints_the_report_and_exits_with_the_criteria_code(data_dir: Path) -> None:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20),
        write_result_folder(data_dir, mode=AeroMode.STRAIGHT_MODE, drag=0.95, lift=-1.60),
    ]

    exit_code, output = invoke("--bucket-url", BUCKET_URL, *folders)

    assert exit_code == ExitCode.CRITERIA_FAILED
    assert "FAILED" in output
    assert len(load_manifest(data_dir).files) == 2


@pytest.mark.usefixtures("git_repository")
def test_an_archive_that_is_not_a_result_exits_with_the_invalid_result_code(data_dir: Path) -> None:
    folder = data_dir / "cfd" / "broken"
    folder.mkdir(parents=True)
    (folder / "result.tar.gz").write_bytes(b"not an archive")

    exit_code, _ = invoke("--bucket-url", BUCKET_URL, folder)

    assert exit_code == ExitCode.RESULT_INVALID


@pytest.mark.usefixtures("git_repository")
def test_a_result_without_a_coefficient_column_exits_with_the_invalid_result_code(data_dir: Path) -> None:
    case = write_case(data_dir.parent / "case", drag=0.90, lift=-2.20, iterations=3)
    coefficients = case / "postProcessing" / "forces" / "coefficient.dat"
    coefficients.write_text(coefficients.read_text().replace("Cd ", "Cx ", 1))
    folder = data_dir / "cfd" / "no-drag"
    folder.mkdir(parents=True)
    pack(case, folder / "result.tar.gz")

    exit_code, _ = invoke("--bucket-url", BUCKET_URL, folder)

    assert exit_code == ExitCode.RESULT_INVALID


@pytest.mark.usefixtures("git_repository")
def test_a_bucket_url_that_is_not_https_exits_with_the_invalid_result_code(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    exit_code, _ = invoke("--bucket-url", "http://bucket.example", folder)

    assert exit_code == ExitCode.RESULT_INVALID
    assert not (data_dir / "manifest.json").exists()


def test_without_a_git_commit_the_run_is_rejected_before_anything_is_registered(data_dir: Path) -> None:
    folder = write_result_folder(data_dir)

    exit_code, _ = invoke("--bucket-url", BUCKET_URL, folder)

    assert exit_code == ExitCode.RUN_REJECTED
    assert not (data_dir / "manifest.json").exists()


def test_the_bucket_url_is_required() -> None:
    result = runner.invoke(app, ["aero", "postprocess", "."])

    assert result.exit_code == ExitCode.USAGE_ERROR
