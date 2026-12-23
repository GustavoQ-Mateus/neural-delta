import json
from datetime import datetime
from typing import Annotated, cast

from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, ValidationError

MAXIMUM_ROWS = 20_000
MAXIMUM_REPORTED_PROBLEMS = 3
MAXIMUM_LAP_SECONDS = 1000.0
MAXIMUM_SPEED_KMH = 400
MAXIMUM_PERCENT = 100
MAXIMUM_GEAR = 8
MAXIMUM_DECIMETERS = 1_000_000
MAXIMUM_TYRE_AGE_LAPS = 1000
MAXIMUM_WIND_METERS_PER_SECOND = 100

Seconds = Annotated[float, Field(gt=0, le=MAXIMUM_LAP_SECONDS)]
Decimeters = Annotated[float, Field(ge=-MAXIMUM_DECIMETERS, le=MAXIMUM_DECIMETERS)]
LapCount = Annotated[int, Field(ge=1)]


class Row(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore", allow_inf_nan=False)


class LapRow(Row):
    driver_number: int
    lap_number: LapCount
    date_start: AwareDatetime | None
    lap_duration: Seconds | None
    duration_sector_1: Seconds | None
    duration_sector_2: Seconds | None
    duration_sector_3: Seconds | None
    is_pit_out_lap: bool


class StintRow(Row):
    driver_number: int
    lap_start: LapCount
    lap_end: LapCount
    compound: str | None
    tyre_age_at_start: Annotated[int, Field(ge=0, le=MAXIMUM_TYRE_AGE_LAPS)] | None


class WeatherRow(Row):
    date: AwareDatetime
    pressure: Annotated[float, Field(ge=800, le=1100)]
    air_temperature: Annotated[float, Field(ge=-20, le=60)]
    track_temperature: Annotated[float, Field(ge=-20, le=90)] | None
    humidity: Annotated[float, Field(ge=0, le=MAXIMUM_PERCENT)] | None
    wind_speed: Annotated[float, Field(ge=0, le=MAXIMUM_WIND_METERS_PER_SECOND)] | None


class RaceControlRow(Row):
    date: AwareDatetime
    message: str


class CarDataRow(Row):
    driver_number: int
    date: AwareDatetime
    speed: Annotated[float, Field(ge=0, le=MAXIMUM_SPEED_KMH)]
    throttle: Annotated[float, Field(ge=0, le=MAXIMUM_PERCENT)]
    brake: Annotated[float, Field(ge=0, le=MAXIMUM_PERCENT)]
    n_gear: Annotated[int, Field(ge=0, le=MAXIMUM_GEAR)]


class LocationRow(Row):
    driver_number: int
    date: AwareDatetime
    x: Decimeters
    y: Decimeters


class MalformedDataError(ValueError):
    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def parse_rows[Model: Row](model: type[Model], content: bytes) -> tuple[Model, ...]:
    rows: list[Model] = []
    for index, item in enumerate(_read_list(content)):
        try:
            rows.append(model.model_validate(item))
        except ValidationError as error:
            raise MalformedDataError(_describe(index, error)) from None
    return tuple(rows)


def is_empty_result(content: bytes) -> bool:
    return content.strip() == b"[]"


def seconds_between(start: datetime, moment: datetime) -> float:
    return (moment - start).total_seconds()


def _read_list(content: bytes) -> list[object]:
    try:
        document: object = json.loads(content)
    except ValueError:
        raise MalformedDataError(("document: not valid JSON",)) from None
    if not isinstance(document, list):
        raise MalformedDataError(("document: expected a list",))
    items = cast(list[object], document)
    if not 0 < len(items) <= MAXIMUM_ROWS:
        raise MalformedDataError((f"document: expected 1 to {MAXIMUM_ROWS} rows",))
    return items


def _describe(index: int, error: ValidationError) -> tuple[str, ...]:
    return tuple(
        f"{'.'.join([str(index), *(str(part) for part in detail['loc'])])}: {detail['msg']}"
        for detail in error.errors()[:MAXIMUM_REPORTED_PROBLEMS]
    )
