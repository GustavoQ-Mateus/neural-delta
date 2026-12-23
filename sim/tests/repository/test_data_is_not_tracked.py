import subprocess
from pathlib import Path

import pytest

REPOSITORY_ROOT = Path(__file__).parents[3]
THIRD_PARTY_DATA_DIRECTORIES = ("data", "web/public/track")


@pytest.mark.parametrize("directory", THIRD_PARTY_DATA_DIRECTORIES)
def test_no_file_derived_from_third_party_data_is_tracked_by_git(directory: str) -> None:
    result = subprocess.run(
        ["git", "ls-files", directory],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout == ""


@pytest.mark.parametrize("directory", THIRD_PARTY_DATA_DIRECTORIES)
def test_git_ignores_a_new_file_derived_from_third_party_data(directory: str) -> None:
    result = subprocess.run(
        ["git", "check-ignore", "--quiet", f"{directory}/synthetic.json"],
        cwd=REPOSITORY_ROOT,
        check=False,
    )

    assert result.returncode == 0
