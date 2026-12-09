import json
from pathlib import Path

import pytest
from cfd_cases import GEOMETRY_VERSION, STL_SHA256, write_result_folder
from geometry_cases import write_geometry_folder
from typer.testing import CliRunner

from neural_delta.aero.mode import AeroMode
from neural_delta.cli.app import ExitCode, app

pytestmark = [pytest.mark.integration, pytest.mark.usefixtures("configured_environment")]

BUCKET_URL = "https://example-results.s3.us-east-1.amazonaws.com"
runner = CliRunner()


def prepared_folders(data_dir: Path) -> list[Path]:
    folders = [
        write_result_folder(data_dir, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20, with_fields=True),
        write_result_folder(data_dir, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-1.60, with_fields=True),
    ]
    write_geometry_folder(data_dir, GEOMETRY_VERSION, STL_SHA256)
    return folders


def postprocess(folders: list[Path]) -> int:
    arguments = ["aero", "postprocess", "--bucket-url", BUCKET_URL, *(str(folder) for folder in folders)]
    return runner.invoke(app, arguments).exit_code


def scene(output: Path, folders: list[Path]) -> tuple[int, str]:
    result = runner.invoke(app, ["aero", "scene", "--output", str(output), *(str(folder) for folder in folders)])
    return result.exit_code, result.stdout


@pytest.mark.usefixtures("git_repository")
def test_the_scene_is_written_to_the_output_folder_and_the_command_prints_it(data_dir: Path, tmp_path: Path) -> None:
    folders = prepared_folders(data_dir)
    assert postprocess(folders) == 0
    output = tmp_path / "aero"

    exit_code, stdout = scene(output, folders)

    assert exit_code == 0, stdout
    assert stdout.strip() == str(output)
    assert sorted(path.name for path in output.iterdir()) == ["CORNER_MODE.glb", "STRAIGHT_MODE.glb", "scene.json"]
    document = json.loads((output / "scene.json").read_bytes())
    assert document["provenance"]["geometry_version"] == GEOMETRY_VERSION


@pytest.mark.usefixtures("git_repository")
def test_results_that_postprocess_did_not_register_are_refused_with_the_invalid_result_code(
    data_dir: Path,
    tmp_path: Path,
) -> None:
    folders = prepared_folders(data_dir)

    exit_code, _ = scene(tmp_path / "aero", folders)

    assert exit_code == ExitCode.RESULT_INVALID
    assert not (tmp_path / "aero").exists()


def test_without_a_git_commit_the_scene_is_rejected(data_dir: Path, tmp_path: Path) -> None:
    folders = prepared_folders(data_dir)

    exit_code, _ = scene(tmp_path / "aero", folders)

    assert exit_code == ExitCode.RUN_REJECTED
    assert not (tmp_path / "aero").exists()


def test_the_output_folder_is_required() -> None:
    result = runner.invoke(app, ["aero", "scene", "."])

    assert result.exit_code == ExitCode.USAGE_ERROR
