import json
import os
import tempfile
from collections.abc import Sequence
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from neural_delta.telemetry.reference_lap import ReferenceLap
from neural_delta.telemetry.session import Session
from neural_delta.telemetry.timed_lap import LapRefusedError, LapSeries, resampled
from neural_delta.track.track import FloatArray

SCHEMA_VERSION = "1.0.0"
TRACK_ID = "interlagos"
MAXIMUM_SAMPLE_STEP_METERS = 10.0
MAXIMUM_LAP_FILE_BYTES = 1_000_000
MAXIMUM_SESSION_FILE_BYTES = 2_000_000
DECIMALS = 3
TIME_ROUNDING_SECONDS = 0.001
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True, slots=True)
class Credit:
    name: str
    url: str
    license: str


CREDITS = (
    Credit(
        name="racetrack-database, TU Munich", url="https://github.com/TUMFTM/racetrack-database", license="LGPL-3.0"
    ),
    Credit(name="OpenStreetMap contributors", url="https://www.openstreetmap.org/copyright", license="ODbL-1.0"),
    Credit(name="OpenF1", url="https://openf1.org/", license="CC-BY-NC-SA-4.0"),
)


class ExportError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"track export refused: {reason}")
        self.reason = reason


def track_lap_document(
    lap: ReferenceLap,
    *,
    data_manifest_sha256: str,
    generator_commit: str,
    generated_at: datetime,
) -> dict[str, Any]:
    distance = np.round(lap.track.distance, DECIMALS)
    length = round(lap.track.length, DECIMALS)
    if distance[0] != 0 or (np.diff(distance) <= 0).any() or distance[-1] >= length:
        raise ExportError("the centerline distance must start at zero, increase and stay below the length")
    samples = lap.resampled(MAXIMUM_SAMPLE_STEP_METERS)
    return {
        **_header(data_manifest_sha256, generator_commit, generated_at),
        "track": {
            "id": TRACK_ID,
            "length": length,
            "centerline": _rounded(lap.track.centerline),
            "centerline_distance": distance.tolist(),
            "left_boundary": _rounded(lap.track.left_boundary),
            "right_boundary": _rounded(lap.track.right_boundary),
            "minimum_curvature_line": _rounded(lap.minimum_curvature_line),
        },
        "lap": {
            "season": lap.season,
            "date": lap.local_date.isoformat(),
            "session": lap.session,
            "compound": lap.compound,
            "lap_time": lap.lap_time,
            "sector_times": list(lap.sector_times),
            "samples": _samples(samples),
        },
    }


def session_laps_document(
    reference: ReferenceLap,
    session: Session,
    *,
    data_manifest_sha256: str,
    generator_commit: str,
    generated_at: datetime,
) -> dict[str, Any]:
    grid = reference.resampled(MAXIMUM_SAMPLE_STEP_METERS)
    laps = [
        _driver_lap(
            "A",
            number=reference.lap_number,
            compound=reference.compound,
            lap_time=reference.lap_time,
            sector_times=reference.sector_times,
            samples=grid,
            times=reference.timeline.time_at(grid.distance),
        )
    ]
    for other in session.comparisons:
        try:
            samples = resampled(other.measured, reference.track.length, MAXIMUM_SAMPLE_STEP_METERS, other.gap_distances)
        except LapRefusedError as error:
            raise LapRefusedError(error.code, f"lap {other.letter}: {error.reason}") from None
        laps.append(
            _driver_lap(
                other.letter,
                number=other.lap_number,
                compound=other.compound,
                lap_time=other.lap_time,
                sector_times=other.sector_times,
                samples=samples,
                times=other.timeline.time_at(samples.distance),
            )
        )
    weather = session.weather
    return {
        **_header(data_manifest_sha256, generator_commit, generated_at),
        "session": {
            "season": reference.season,
            "date": reference.local_date.isoformat(),
            "id": reference.session,
            "best_sector_times": list(session.best_sector_times),
            "weather": {
                "air_temperature": round(weather.air_temperature, DECIMALS),
                "track_temperature": round(weather.track_temperature, DECIMALS),
                "humidity": round(weather.humidity, DECIMALS),
                "wind_speed": round(weather.wind_speed, DECIMALS),
            },
        },
        "drivers": [
            {"id": lap["id"], "lap": lap["lap"], "stints": [asdict(stint) for stint in stints]}
            for lap, stints in zip(laps, session.stints, strict=True)
        ],
    }


def write_document(document: dict[str, Any], output: Path, maximum_bytes: int = MAXIMUM_LAP_FILE_BYTES) -> int:
    content = json.dumps(document, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(content) >= maximum_bytes:
        raise ExportError(f"the file would have {len(content)} bytes, and the contract keeps it under {maximum_bytes}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as partial:
        partial.write(content)
    try:
        os.replace(partial.name, output)
    finally:
        Path(partial.name).unlink(missing_ok=True)
    return len(content)


def _header(data_manifest_sha256: str, generator_commit: str, generated_at: datetime) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "provenance": {
            "data_manifest_sha256": data_manifest_sha256,
            "generator_git_commit": generator_commit,
            "generated_at": generated_at.astimezone(UTC).strftime(TIMESTAMP_FORMAT),
        },
        "credits": [{"name": credit.name, "url": credit.url, "license": credit.license} for credit in CREDITS],
    }


def _driver_lap(
    letter: str,
    *,
    number: int,
    compound: str,
    lap_time: float,
    sector_times: tuple[float, float, float],
    samples: LapSeries,
    times: FloatArray,
) -> dict[str, Any]:
    rounded = np.round(np.where(times > 0, times, 0.0), DECIMALS)
    if times[0] < -TIME_ROUNDING_SECONDS or (np.diff(rounded) <= 0).any():
        raise ExportError(f"lap {letter}: the time must start at zero and increase with the distance")
    return {
        "id": letter,
        "lap": {
            "number": number,
            "compound": compound,
            "lap_time": lap_time,
            "sector_times": list(sector_times),
            "samples": [
                sample | {"time": time} for sample, time in zip(_samples(samples), rounded.tolist(), strict=True)
            ],
        },
    }


def _samples(series: LapSeries) -> list[dict[str, Any]]:
    return [
        {
            "distance": distance,
            "speed": speed,
            "throttle": throttle,
            "brake": brake,
            "gear": gear,
            "interpolated": interpolated,
        }
        for distance, speed, throttle, brake, gear, interpolated in zip(
            _values(series.distance),
            _values(series.speed),
            _values(series.throttle),
            series.brake.tolist(),
            series.gear.tolist(),
            series.interpolated.tolist(),
            strict=True,
        )
    ]


def _values(array: FloatArray) -> Sequence[float]:
    return np.round(array, DECIMALS).tolist()


def _rounded(points: FloatArray) -> list[list[float]]:
    return np.round(points, DECIMALS).tolist()
