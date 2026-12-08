import logging
import os
import subprocess
from collections.abc import Generator
from pathlib import Path

import pytest
import structlog

COMMITTER_OPTIONS = ("-c", "user.name=Synthetic Driver", "-c", "user.email=driver@example.invalid")

os.environ["MLFLOW_CONFIGURE_LOGGING"] = "false"
os.environ["MLFLOW_DISABLE_AGENT_HINT"] = "1"
os.environ["MLFLOW_DISABLE_TELEMETRY"] = "true"


@pytest.fixture(autouse=True)
def isolated_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in [name for name in os.environ if name.upper().startswith(("ND_", "GIT_"))]:
        monkeypatch.delenv(name)
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", os.devnull)
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.parent))
    monkeypatch.chdir(tmp_path)


@pytest.fixture(autouse=True)
def restored_logging() -> Generator[None]:
    root_logger = logging.getLogger()
    handlers = list(root_logger.handlers)
    level = root_logger.level
    yield
    root_logger.handlers = handlers
    root_logger.setLevel(level)
    logging.captureWarnings(False)
    structlog.reset_defaults()
    structlog.contextvars.clear_contextvars()


@pytest.fixture
def data_dir(tmp_path: Path) -> Path:
    return tmp_path / "data"


@pytest.fixture
def configured_environment(data_dir: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ND_DATA_DIR", str(data_dir))
    monkeypatch.setenv("ND_MLFLOW_TRACKING_URI", f"sqlite:///{(data_dir / 'mlflow' / 'mlflow.db').as_posix()}")


@pytest.fixture
def git_repository(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    repository = tmp_path / "repository"
    repository.mkdir()
    (repository / "tracked.txt").write_text("synthetic", encoding="utf-8")
    for arguments in (("init",), ("add", "tracked.txt"), (*COMMITTER_OPTIONS, "commit", "-m", "synthetic")):
        subprocess.run(["git", *arguments], cwd=repository, check=True, capture_output=True)
    monkeypatch.chdir(repository)
    return repository
