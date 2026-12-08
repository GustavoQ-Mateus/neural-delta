from enum import StrEnum
from pathlib import Path
from typing import Annotated

from pydantic import StringConstraints, ValidationError
from pydantic_settings import BaseSettings, SettingsConfigDict

ENVIRONMENT_PREFIX = "ND_"


class LogLevel(StrEnum):
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix=ENVIRONMENT_PREFIX,
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
        frozen=True,
    )

    data_dir: Path
    mlflow_tracking_uri: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    log_level: LogLevel = LogLevel.INFO


class InvalidSettingsError(Exception):
    def __init__(self, variables: tuple[str, ...]) -> None:
        super().__init__(f"invalid or missing configuration: {', '.join(variables)}")
        self.variables = variables


def load_settings() -> Settings:
    try:
        return Settings.model_validate({})
    except ValidationError as error:
        variables = tuple(f"{ENVIRONMENT_PREFIX}{str(detail['loc'][0]).upper()}" for detail in error.errors())
        raise InvalidSettingsError(variables) from None
