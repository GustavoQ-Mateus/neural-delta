import json
import logging
import warnings
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
import structlog

from neural_delta.platform.config import LogLevel
from neural_delta.platform.logs import configure_logging


def log_lines(output: str) -> list[dict[str, Any]]:
    return [json.loads(line) for line in output.splitlines()]


def test_event_is_one_json_line_with_level_and_utc_timestamp(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(LogLevel.INFO)

    structlog.get_logger().info("lap_started", lap=1)

    (line,) = log_lines(capsys.readouterr().err)
    assert line["event"] == "lap_started"
    assert line["level"] == "info"
    assert line["timestamp"].endswith("Z")
    assert datetime.fromisoformat(line["timestamp"]).utcoffset() == timedelta(0)
    assert "run_id" not in line


def test_library_records_and_warnings_are_json_and_carry_the_run_id(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(LogLevel.INFO)

    with structlog.contextvars.bound_contextvars(run_id="abc"):
        logging.getLogger("some.library").warning("library %s", "warning")
        warnings.warn("synthetic deprecation", UserWarning, stacklevel=1)

    lines = log_lines(capsys.readouterr().err)
    assert [line["run_id"] for line in lines] == ["abc", "abc"]
    assert lines[0]["event"] == "library warning"
    assert "synthetic deprecation" in lines[1]["event"]


def test_library_information_records_are_dropped_as_noise(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(LogLevel.INFO)

    logging.getLogger("some.library").info("migration step")

    assert capsys.readouterr().err == ""


def test_home_directory_never_appears_in_output(capsys: pytest.CaptureFixture[str]) -> None:
    configure_logging(LogLevel.INFO)
    private_file = Path.home() / "secret-folder" / "file.txt"

    try:
        raise FileNotFoundError(str(private_file))
    except FileNotFoundError:
        structlog.get_logger().exception("read_failed", path=str(private_file))

    output = capsys.readouterr().err
    (line,) = log_lines(output)
    assert str(Path.home()) not in line["path"] + line["exception"]
    assert Path.home().as_posix() not in line["path"] + line["exception"]
    assert line["path"].startswith("~")
