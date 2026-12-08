import subprocess
from pathlib import Path

REPOSITORY_ROOT = Path(__file__).parents[3]


def test_no_file_under_data_is_tracked_by_git() -> None:
    result = subprocess.run(
        ["git", "ls-files", "data"],
        cwd=REPOSITORY_ROOT,
        capture_output=True,
        text=True,
        check=True,
    )

    assert result.stdout == ""
