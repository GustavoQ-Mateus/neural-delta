from pathlib import Path

import pytest

from neural_delta.platform.config import InvalidSettingsError, LogLevel, load_settings


@pytest.mark.usefixtures("configured_environment")
def test_required_variables_present_loads_settings_with_info_level(data_dir: Path) -> None:
    settings = load_settings()

    assert settings.data_dir == data_dir
    assert settings.log_level is LogLevel.INFO


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize("variable", ["ND_DATA_DIR", "ND_MLFLOW_TRACKING_URI"])
def test_required_variable_missing_names_it(variable: str, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(variable)

    with pytest.raises(InvalidSettingsError) as raised:
        load_settings()

    assert raised.value.variables == (variable,)


@pytest.mark.usefixtures("configured_environment")
@pytest.mark.parametrize(
    ("variable", "value"),
    [
        ("ND_DATA_DIR", ""),
        ("ND_MLFLOW_TRACKING_URI", "   "),
        ("ND_LOG_LEVEL", "verbose"),
    ],
)
def test_invalid_value_names_the_variable_without_the_value(
    variable: str,
    value: str,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(variable, value)

    with pytest.raises(InvalidSettingsError) as raised:
        load_settings()

    assert raised.value.variables == (variable,)
    assert str(raised.value) == f"invalid or missing configuration: {variable}"


def test_env_file_in_working_directory_is_read_and_unknown_entries_are_ignored(tmp_path: Path) -> None:
    lines = ["ND_DATA_DIR=from-file", "ND_MLFLOW_TRACKING_URI=sqlite:///file.db", "UNRELATED=1"]
    (tmp_path / ".env").write_text("\n".join(lines), encoding="utf-8")

    settings = load_settings()

    assert settings.data_dir == Path("from-file")
    assert settings.mlflow_tracking_uri == "sqlite:///file.db"
