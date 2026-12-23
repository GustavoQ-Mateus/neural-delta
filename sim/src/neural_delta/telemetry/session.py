from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from neural_delta.telemetry.comparison import LAP_LETTERS, ComparisonLap, load_comparison_laps
from neural_delta.telemetry.fetch import verified_paths
from neural_delta.telemetry.openf1 import LapRow, RaceControlRow, StintRow, WeatherRow, parse_rows
from neural_delta.telemetry.reference_lap import KELVIN_AT_ZERO_CELSIUS, ReferenceLap
from neural_delta.telemetry.selection import deleted_laps, select_fastest_laps
from neural_delta.telemetry.sources import Event, session_files
from neural_delta.telemetry.timed_lap import PERCENT, LapRefusedError

TYRE_COMPOUNDS = ("SOFT", "MEDIUM", "HARD", "INTERMEDIATE", "WET")


@dataclass(frozen=True, slots=True)
class Weather:
    air_temperature: float
    track_temperature: float
    humidity: float
    wind_speed: float


@dataclass(frozen=True, slots=True)
class Stint:
    compound: str
    first_lap: int
    last_lap: int
    tyre_age_at_end: int


@dataclass(frozen=True, slots=True, eq=False)
class Session:
    comparisons: tuple[ComparisonLap, ...]
    best_sector_times: tuple[float, float, float]
    weather: Weather
    stints: tuple[tuple[Stint, ...], ...]


def load_session(data_dir: Path, event: Event, reference: ReferenceLap) -> Session:
    comparisons = load_comparison_laps(data_dir, event, reference)
    if not comparisons:
        raise LapRefusedError("no_comparison_lap", "the session has no other car with a usable lap")
    files = session_files(event)
    if files.weather not in verified_paths(data_dir, (files.weather,)):
        raise LapRefusedError(
            "missing_data", f"{files.weather} not in the data directory, run neural-delta data fetch first"
        )
    laps = parse_rows(LapRow, (data_dir / files.laps).read_bytes())
    stints = parse_rows(StintRow, (data_dir / files.stints).read_bytes())
    messages = parse_rows(RaceControlRow, (data_dir / files.race_control).read_bytes())
    selected = select_fastest_laps(event, laps, stints, messages)
    return Session(
        comparisons=comparisons,
        best_sector_times=best_sector_times(laps, messages),
        weather=median_weather(parse_rows(WeatherRow, (data_dir / files.weather).read_bytes())),
        stints=tuple(
            _stints_of(chosen.driver_number, letter, stints)
            for letter, chosen in zip(LAP_LETTERS, selected, strict=False)
        ),
    )


def best_sector_times(laps: Sequence[LapRow], messages: Sequence[RaceControlRow]) -> tuple[float, float, float]:
    deleted = deleted_laps(messages)
    counted = [lap for lap in laps if (lap.driver_number, lap.lap_number) not in deleted]
    first = _fastest([lap.duration_sector_1 for lap in counted])
    second = _fastest([lap.duration_sector_2 for lap in counted])
    third = _fastest([lap.duration_sector_3 for lap in counted])
    return first, second, third


def median_weather(rows: Sequence[WeatherRow]) -> Weather:
    return Weather(
        air_temperature=float(np.median([row.air_temperature for row in rows])) + KELVIN_AT_ZERO_CELSIUS,
        track_temperature=_median("track_temperature", [row.track_temperature for row in rows])
        + KELVIN_AT_ZERO_CELSIUS,
        humidity=_median("humidity", [row.humidity for row in rows]) / PERCENT,
        wind_speed=_median("wind_speed", [row.wind_speed for row in rows]),
    )


def _median(name: str, readings: list[float | None]) -> float:
    measured = [reading for reading in readings if reading is not None]
    if not measured:
        raise LapRefusedError("incomplete_weather", f"the session has no reading of {name}")
    return float(np.median(measured))


def _fastest(times: list[float | None]) -> float:
    measured = [time for time in times if time is not None]
    if not measured:
        raise LapRefusedError("no_sector_time", "the session has a sector without any counted time")
    return min(measured)


def _stints_of(car: int, letter: str, stints: Sequence[StintRow]) -> tuple[Stint, ...]:
    found: list[Stint] = []
    for row in sorted((row for row in stints if row.driver_number == car), key=lambda row: row.lap_start):
        compound, age = row.compound, row.tyre_age_at_start
        if compound is None or compound not in TYRE_COMPOUNDS or age is None or row.lap_end < row.lap_start:
            raise LapRefusedError(
                "incomplete_stint", f"lap {letter}: a stint has no known compound, tyre age or lap range"
            )
        found.append(Stint(compound, row.lap_start, row.lap_end, age + row.lap_end - row.lap_start + 1))
    return tuple(found)
