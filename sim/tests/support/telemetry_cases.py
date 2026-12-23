import json
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
from numpy.typing import NDArray

from neural_delta.platform.data_manifest import add_file
from neural_delta.telemetry.sources import Event, comparison_files, session_files, track_files

DRIVER_NUMBER = 77
RIVAL_NUMBER = 88
SESSION_KEY = 9000
LAP_NUMBER = 4
FINISH_LINE = 137.0
ROTATION = 0.4
TRANSLATION = (361.0, 531.0)
LEFT_WIDTH = 6.0
RIGHT_WIDTH = 7.0
SAMPLE_SECONDS = 0.24
LOCATION_LAG_SECONDS = 0.1
PADDING_SECONDS = 5.0
LAP_START = datetime(2026, 11, 6, 19, 26, 49, 306000, tzinfo=UTC)
TIME_STEP = 0.001

type FloatArray = NDArray[np.float64]


def centerline() -> FloatArray:
    angles = np.linspace(0.0, 2 * np.pi, 800, endpoint=False)
    radius = 620 + 130 * np.cos(2 * angles) + 70 * np.sin(3 * angles) + 40 * np.cos(angles)
    return np.column_stack((radius * np.cos(angles), radius * np.sin(angles)))


def track_length() -> float:
    points = centerline()
    return float(np.linalg.norm(np.roll(points, -1, axis=0) - points, axis=1).sum())


def position_at(distance: FloatArray) -> FloatArray:
    points = centerline()
    closed: FloatArray = np.vstack((points, points[:1]))
    steps: FloatArray = np.linalg.norm(np.diff(closed, axis=0), axis=1)
    along: FloatArray = np.concatenate((np.zeros(1), np.cumsum(steps)))
    wrapped = distance % along[-1]
    result: FloatArray = np.empty((len(distance), 2))
    for axis in range(2):
        result[:, axis] = np.interp(wrapped, along, closed[:, axis])
    return result


def speed_at(distance: FloatArray) -> FloatArray:
    return 62.0 + 18.0 * np.sin(2 * np.pi * 3 * distance / track_length())


def motion() -> tuple[FloatArray, FloatArray]:
    times = np.arange(-PADDING_SECONDS - 1, 100.0, TIME_STEP)
    start = int(np.argmin(np.abs(times)))
    distance = np.zeros(len(times))
    for index in range(start + 1, len(times)):
        distance[index] = distance[index - 1] + float(speed_at(distance[index - 1 : index])[0]) * TIME_STEP
    for index in range(start - 1, -1, -1):
        distance[index] = distance[index + 1] - float(speed_at(distance[index + 1 : index + 2])[0]) * TIME_STEP
    return times, distance


TIMES, DISTANCES = motion()
LAP_TIME = round(float(np.interp(track_length(), DISTANCES, TIMES)), 3)


def car_position(points: FloatArray, angle: float = ROTATION) -> FloatArray:
    cosine, sine = np.cos(angle), np.sin(angle)
    rotation = np.array([[cosine, -sine], [sine, cosine]])
    return (points - np.array(TRANSLATION)) @ rotation


def stamp(seconds: float) -> str:
    return (LAP_START + timedelta(seconds=seconds)).isoformat()


EVENT = Event(
    season=2026,
    name="synthetic",
    session="practice_2",
    session_key=SESSION_KEY,
    local_time=timezone(timedelta(hours=-3)),
    track_file="Synthetic.csv",
    expected_lap_number=LAP_NUMBER,
    expected_lap_time=LAP_TIME,
)


def sample_times(first: float) -> FloatArray:
    return np.arange(first, LAP_TIME + PADDING_SECONDS, SAMPLE_SECONDS)


def car_data_rows(times: FloatArray | None = None, pace: float = 1.0) -> list[dict[str, Any]]:
    times = sample_times(-PADDING_SECONDS) if times is None else times
    speeds = speed_at(np.interp(times * pace, TIMES, DISTANCES)) * 3.6 * pace
    return [
        {
            "date": stamp(float(time)),
            "session_key": SESSION_KEY,
            "driver_number": DRIVER_NUMBER,
            "speed": round(float(speed)),
            "throttle": 100 if speed > 220 else 40,
            "brake": 0 if speed > 180 else 100,
            "n_gear": min(8, max(1, int(speed // 40))),
            "rpm": 10000,
            "drs": None,
        }
        for time, speed in zip(times, speeds, strict=True)
    ]


def location_rows(times: FloatArray | None = None, pace: float = 1.0) -> list[dict[str, Any]]:
    times = sample_times(-PADDING_SECONDS + LOCATION_LAG_SECONDS) if times is None else times
    along = FINISH_LINE + np.interp(times * pace, TIMES, DISTANCES)
    decimeters = np.round(car_position(position_at(along)) * 10).astype(int)
    return [
        {
            "date": stamp(float(time)),
            "session_key": SESSION_KEY,
            "driver_number": DRIVER_NUMBER,
            "x": int(x),
            "y": int(y),
            "z": 7700,
        }
        for time, (x, y) in zip(times, decimeters, strict=True)
    ]


RIVAL_LAP_TIME = round(LAP_TIME + 1, 3)
RIVAL_PACE = LAP_TIME / RIVAL_LAP_TIME


def rival_times(first: float) -> FloatArray:
    return np.arange(first, RIVAL_LAP_TIME + PADDING_SECONDS, SAMPLE_SECONDS)


def of_rival(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row | {"driver_number": RIVAL_NUMBER} for row in rows]


def rival_car_data_rows(times: FloatArray | None = None) -> list[dict[str, Any]]:
    times = rival_times(-PADDING_SECONDS) if times is None else times
    return of_rival(car_data_rows(times, RIVAL_PACE))


def rival_location_rows(times: FloatArray | None = None) -> list[dict[str, Any]]:
    times = rival_times(-PADDING_SECONDS + LOCATION_LAG_SECONDS) if times is None else times
    return of_rival(location_rows(times, RIVAL_PACE))


def lap_row(number: int, driver: int, duration: float | None, **changes: Any) -> dict[str, Any]:
    third = None if duration is None else round(duration / 3, 3)
    last = None if duration is None or third is None else round(duration - 2 * third, 3)
    row: dict[str, Any] = {
        "session_key": SESSION_KEY,
        "driver_number": driver,
        "lap_number": number,
        "date_start": LAP_START.isoformat(),
        "lap_duration": duration,
        "duration_sector_1": third,
        "duration_sector_2": third,
        "duration_sector_3": last,
        "is_pit_out_lap": False,
    }
    return row | changes


def stint_row(driver: int, compound: str, lap_start: int = 1, lap_end: int = 30) -> dict[str, Any]:
    return {
        "session_key": SESSION_KEY,
        "driver_number": driver,
        "stint_number": 1,
        "lap_start": lap_start,
        "lap_end": lap_end,
        "compound": compound,
        "tyre_age_at_start": 0,
    }


def race_control_row(message: str) -> dict[str, Any]:
    return {"date": LAP_START.isoformat(), "session_key": SESSION_KEY, "category": "Other", "message": message}


def weather_row(pressure: float = 925.5, air_temperature: float = 20.0, seconds: float = 0.0) -> dict[str, Any]:
    return {
        "date": stamp(seconds),
        "session_key": SESSION_KEY,
        "pressure": pressure,
        "air_temperature": air_temperature,
        "track_temperature": 35.0,
        "humidity": 85.0,
        "rainfall": 0,
        "wind_speed": 2.0,
        "wind_direction": 180,
    }


def centerline_csv() -> bytes:
    rows = [f"{x:.6f},{y:.6f},{RIGHT_WIDTH},{LEFT_WIDTH}" for x, y in centerline()]
    return "\n".join(["# x_m,y_m,w_tr_right_m,w_tr_left_m", *rows, ""]).encode()


def raceline_csv() -> bytes:
    rows = [f"{x:.6f},{y:.6f}" for x, y in centerline()]
    return "\n".join(["# x_m,y_m", *rows, ""]).encode()


def as_json(rows: list[dict[str, Any]]) -> bytes:
    return json.dumps(rows).encode()


@dataclass
class SyntheticSession:
    laps: list[dict[str, Any]] = field(
        default_factory=lambda: [
            lap_row(3, DRIVER_NUMBER, LAP_TIME + 2),
            lap_row(LAP_NUMBER, DRIVER_NUMBER, LAP_TIME),
            lap_row(5, RIVAL_NUMBER, RIVAL_LAP_TIME),
        ]
    )
    stints: list[dict[str, Any]] = field(
        default_factory=lambda: [stint_row(DRIVER_NUMBER, "SOFT"), stint_row(RIVAL_NUMBER, "MEDIUM")]
    )
    race_control: list[dict[str, Any]] = field(
        default_factory=lambda: [race_control_row("GREEN LIGHT - PIT EXIT OPEN")]
    )
    weather: list[dict[str, Any]] = field(default_factory=lambda: [weather_row()])
    car_data: list[dict[str, Any]] = field(default_factory=car_data_rows)
    location: list[dict[str, Any]] = field(default_factory=location_rows)
    rival_car_data: list[dict[str, Any]] = field(default_factory=rival_car_data_rows)
    rival_location: list[dict[str, Any]] = field(default_factory=rival_location_rows)

    def files(self) -> dict[str, bytes]:
        return {
            "centerline": centerline_csv(),
            "raceline": raceline_csv(),
            "laps": as_json(self.laps),
            "stints": as_json(self.stints),
            "weather": as_json(self.weather),
            "race_control": as_json(self.race_control),
            "car_data": as_json(self.car_data),
            "location": as_json(self.location),
            "car_data_rank_2": as_json(self.rival_car_data),
            "location_rank_2": as_json(self.rival_location),
        }


def store_session(data_dir: Path, session: SyntheticSession) -> None:
    track, files = track_files(EVENT), session_files(EVENT)
    content = session.files()
    rival = comparison_files(EVENT)[0]
    paths = {
        "centerline": track.centerline,
        "raceline": track.raceline,
        "laps": files.laps,
        "stints": files.stints,
        "weather": files.weather,
        "race_control": files.race_control,
        "car_data": files.car_data,
        "location": files.location,
        "car_data_rank_2": rival.car_data,
        "location_rank_2": rival.location,
    }
    for name, path in paths.items():
        target = data_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content[name])
        add_file(
            data_dir,
            target,
            source="synthetic",
            url=f"https://example.invalid/{name}",
            license_name="CC0-1.0",
            downloaded_at=LAP_START,
        )
