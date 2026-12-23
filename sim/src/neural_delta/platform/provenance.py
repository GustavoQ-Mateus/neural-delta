import platform
import subprocess
from importlib import metadata
from pathlib import Path

GIT_TIMEOUT_SECONDS = 30
TRACKED_PACKAGES = (
    "build123d",
    "cadquery-ocp-novtk",
    "mlflow",
    "numpy",
    "pydantic",
    "pydantic-settings",
    "pygltflib",
    "scipy",
    "structlog",
    "typer",
)


def git_commit(directory: Path) -> str | None:
    output = _git(directory, "rev-parse", "HEAD")
    return output.strip() if output else None


def git_dirty(directory: Path) -> bool | None:
    output = _git(directory, "status", "--porcelain")
    return None if output is None else bool(output.strip())


def repository_root(directory: Path) -> Path | None:
    output = _git(directory, "rev-parse", "--show-toplevel")
    return Path(output.strip()) if output else None


def environment_versions() -> dict[str, str]:
    packages = {name: metadata.version(name) for name in TRACKED_PACKAGES}
    return {"python": platform.python_version(), "os": platform.platform(), **packages}


def _git(directory: Path, *arguments: str) -> str | None:
    try:
        result = subprocess.run(
            ["git", *arguments],
            cwd=directory,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            check=False,
            timeout=GIT_TIMEOUT_SECONDS,
        )
    except FileNotFoundError, subprocess.TimeoutExpired:
        return None
    return result.stdout if result.returncode == 0 else None
