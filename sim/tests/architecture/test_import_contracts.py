import os
import shutil
import subprocess
import sysconfig
from pathlib import Path

import pytest

PROJECT_ROOT = Path(__file__).parents[2]
LINT_IMPORTS = Path(sysconfig.get_path("scripts")) / "lint-imports"


def lint_imports(project: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [str(LINT_IMPORTS), "pyproject.toml", "--no-cache", "--no-logo"],
        cwd=project,
        env={**os.environ, "PYTHONPATH": str(project / "src"), "PYTHONUTF8": "1"},
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )


def copy_project(destination: Path) -> Path:
    shutil.copytree(PROJECT_ROOT / "src", destination / "src", ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copy(PROJECT_ROOT / "pyproject.toml", destination / "pyproject.toml")
    return destination


def test_real_package_keeps_every_contract() -> None:
    result = lint_imports(PROJECT_ROOT)

    assert result.returncode == 0, result.stdout + result.stderr
    assert "3 kept, 0 broken" in result.stdout


@pytest.mark.parametrize(
    ("module", "statement", "violation"),
    [
        ("vehicle", "import mlflow", "neural_delta.vehicle -> mlflow"),
        ("track", "import torch", "neural_delta.track -> torch"),
        ("aero", "from urllib.request import urlopen", "neural_delta.aero -> urllib"),
        ("driving", "from neural_delta import platform", "neural_delta.driving -> neural_delta.platform"),
        ("telemetry", "from neural_delta import cli", "neural_delta.telemetry -> neural_delta.cli"),
        ("aero", "import build123d", "neural_delta.aero -> build123d"),
        ("vehicle", "import OCP", "neural_delta.vehicle -> OCP"),
        ("track", "import scipy", "neural_delta.track -> scipy"),
        ("track", "import urllib.request", "neural_delta.track -> urllib"),
        ("track", "from pathlib import Path", "neural_delta.track -> pathlib"),
        ("aero", "from neural_delta import geometry", "neural_delta.aero -> neural_delta.geometry"),
        ("driving", "from neural_delta import cfd_results", "neural_delta.driving -> neural_delta.cfd_results"),
    ],
)
def test_forbidden_import_breaks_the_contract(module: str, statement: str, violation: str, tmp_path: Path) -> None:
    project = copy_project(tmp_path / "project")
    (project / "src" / "neural_delta" / module / "__init__.py").write_text(f"{statement}\n", encoding="utf-8")

    result = lint_imports(project)

    assert result.returncode == 1, result.stdout + result.stderr
    assert violation in result.stdout
