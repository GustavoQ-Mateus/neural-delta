import json
from pathlib import Path

import pytest
from typer.testing import CliRunner

from neural_delta.cli.app import ExitCode, app

SMOKE_ARGUMENTS = ["experiment", "smoke", "--seed", "7"]


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("ND_DATA_DIR", None),
        ("ND_MLFLOW_TRACKING_URI", None),
        ("ND_LOG_LEVEL", "invalid-level-value"),
    ],
)
def test_missing_or_invalid_variable_exits_naming_it(
    variable: str,
    value: str | None,
    data_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    if value is None:
        monkeypatch.delenv(variable)
    else:
        monkeypatch.setenv(variable, value)

    result = CliRunner().invoke(app, SMOKE_ARGUMENTS)

    assert result.exit_code == ExitCode.CONFIG_INVALID
    (line,) = [json.loads(line) for line in result.stderr.splitlines()]
    assert line["event"] == "config_invalid"
    assert line["variables"] == [variable]
    assert "invalid-level-value" not in result.stderr
    assert result.stdout == ""
    assert not data_dir.exists()


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize("arguments", [["experiment", "smoke"], ["experiment", "smoke", "--seed", "-1"]])
def test_absent_or_negative_seed_is_a_usage_error(arguments: list[str], data_dir: Path) -> None:
    result = CliRunner().invoke(app, arguments)

    assert result.exit_code == ExitCode.USAGE_ERROR
    assert not data_dir.exists()
