import math
from collections.abc import Sequence
from dataclasses import astuple, dataclass
from datetime import date, datetime
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from neural_delta.telemetry.alignment import AlignmentError, RigidTransform, align_to_track
from neural_delta.telemetry.fetch import verified_paths
from neural_delta.telemetry.openf1 import (
    CarDataRow,
    LapRow,
    LocationRow,
    RaceControlRow,
    StintRow,
    WeatherRow,
    parse_rows,
    seconds_between,
)
from neural_delta.telemetry.racetrack import read_line, read_track
from neural_delta.telemetry.selection import SelectedLap, select_expected_lap
from neural_delta.telemetry.sources import Event, session_files, track_files
from neural_delta.track.track import FloatArray, Track

MARKED_GAP_SECONDS = 0.5
REFUSED_GAP_SECONDS = 1.0
GAP_DECIMALS = 3
SEARCH_WINDOW_METERS = 150.0
METERS_PER_POSITION_UNIT = 0.1
KMH_PER_METER_PER_SECOND = 3.6
PERCENT = 100.0
BRAKE_THRESHOLD_PERCENT = 50.0
LAG_LIMIT_SECONDS = 1.0
LAG_STEP_SECONDS = 0.01
PASCALS_PER_MILLIBAR = 100.0
KELVIN_AT_ZERO_CELSIUS = 273.15


class ReferenceLapError(Exception):
    def __init__(self, code: str, reason: str) -> None:
        super().__init__(f"reference lap refused: {reason}")
        self.code = code
        self.reason = reason


@dataclass(frozen=True, slots=True, eq=False)
class LapSeries:
    distance: FloatArray
    speed: FloatArray
    throttle: FloatArray
    brake: NDArray[np.bool_]
    gear: NDArray[np.int64]
    interpolated: NDArray[np.bool_]


@dataclass(frozen=True, slots=True)
class AlignmentQuality:
    median_offset: float
    offset_percentile_95: float
    outside_fraction: float


@dataclass(frozen=True, slots=True)
class DistanceCheck:
    integrated_speed: float
    centerline: float
    minimum_curvature_line: float
    closure_error: float
    time_lag: float
    time_lag_residual: float


@dataclass(frozen=True, slots=True, eq=False)
class ReferenceLap:
    season: int
    local_date: date
    session: str
    compound: str
    lap_time: float
    sector_times: tuple[float, float, float]
    track: Track
    minimum_curvature_line: FloatArray
    measured: LapSeries
    gap_distances: tuple[tuple[float, float], ...]
    air_pressure: float
    air_temperature: float
    alignment: AlignmentQuality
    distance_check: DistanceCheck

    @property
    def maximum_speed(self) -> float:
        inside = (self.measured.distance >= 0) & (self.measured.distance < self.track.length)
        return float(self.measured.speed[inside].max())

    def resampled(self, maximum_step: float) -> LapSeries:
        count = math.ceil(self.track.length / maximum_step)
        distance: FloatArray = np.arange(count, dtype=np.float64) * (self.track.length / count)
        source = self.measured
        if source.distance[0] > 0 or source.distance[-1] < distance[-1]:
            raise ReferenceLapError("lap_not_covered", "the measured samples do not reach both ends of the lap")
        nearest = np.abs(source.distance[None, :] - distance[:, None]).argmin(axis=1)
        return LapSeries(
            distance=distance,
            speed=np.interp(distance, source.distance, source.speed),
            throttle=np.interp(distance, source.distance, source.throttle),
            brake=source.brake[nearest],
            gear=source.gear[nearest],
            interpolated=_inside(distance, self.gap_distances),
        )


@dataclass(frozen=True, slots=True, eq=False)
class _Series:
    times: FloatArray
    values: FloatArray

    def bracketing(self, first_instant: float, last_instant: float) -> slice:
        first = max(int(np.searchsorted(self.times, first_instant, side="right")) - 1, 0)
        last = min(int(np.searchsorted(self.times, last_instant, side="left")) + 1, len(self.times))
        return slice(first, last)


def marked_gaps(times: FloatArray, duration: float, name: str) -> list[tuple[float, float]]:
    if len(times) < 2 or times[0] > 0 or times[-1] < duration:
        raise ReferenceLapError("lap_not_covered", f"the {name} samples do not cover the whole lap")
    marked: list[tuple[float, float]] = []
    for start, end in zip(times[:-1], times[1:], strict=True):
        gap = round(float(end - start), GAP_DECIMALS)
        if end <= 0 or start >= duration or gap <= MARKED_GAP_SECONDS:
            continue
        if gap > REFUSED_GAP_SECONDS:
            where = f"a gap of {gap} s at {float(start):.1f} s of the lap"
            raise ReferenceLapError("telemetry_gap", f"the {name} has {where}, above {REFUSED_GAP_SECONDS} s")
        marked.append((float(start), float(end)))
    return marked


def load_reference_lap(data_dir: Path, event: Event) -> ReferenceLap:
    track_paths, session = track_files(event), session_files(event)
    paths = (*astuple(track_paths), *astuple(session))
    stored = verified_paths(data_dir, paths)
    missing = [path for path in paths if path not in stored]
    if missing:
        raise ReferenceLapError(
            "missing_data",
            f"{', '.join(missing)} not in the data directory or the manifest, run neural-delta data fetch first",
        )
    selected = select_expected_lap(
        event,
        parse_rows(LapRow, (data_dir / session.laps).read_bytes()),
        parse_rows(StintRow, (data_dir / session.stints).read_bytes()),
        parse_rows(RaceControlRow, (data_dir / session.race_control).read_bytes()),
    )
    return build_reference_lap(
        event,
        selected,
        track=read_track((data_dir / track_paths.centerline).read_bytes()),
        minimum_curvature_line=read_line((data_dir / track_paths.raceline).read_bytes()),
        car_data=parse_rows(CarDataRow, (data_dir / session.car_data).read_bytes()),
        location=parse_rows(LocationRow, (data_dir / session.location).read_bytes()),
        weather=parse_rows(WeatherRow, (data_dir / session.weather).read_bytes()),
    )


def build_reference_lap(
    event: Event,
    selected: SelectedLap,
    *,
    track: Track,
    minimum_curvature_line: FloatArray,
    car_data: Sequence[CarDataRow],
    location: Sequence[LocationRow],
    weather: Sequence[WeatherRow],
) -> ReferenceLap:
    duration = selected.duration
    car = _car_series(selected.start, car_data)
    positions = _position_series(selected.start, location)
    car_gaps = marked_gaps(car.times, duration, "car data")
    position_gaps = marked_gaps(positions.times, duration, "position")

    in_lap = (positions.times >= 0) & (positions.times <= duration)
    try:
        transform = align_to_track(positions.values[in_lap], track)
    except AlignmentError as error:
        raise ReferenceLapError("alignment_failed", str(error)) from None
    quality = _quality(track, transform.apply(positions.values[in_lap]))

    car_covering = car.bracketing(0.0, duration)
    car_times, car_values = car.times[car_covering], car.values[car_covering]
    covering = positions.bracketing(min(0.0, float(car_times[0])), max(duration, float(car_times[-1])))
    times = positions.times[covering]
    lap_track, distance = _distances(track, transform, _Series(times, positions.values[covering]))
    placed = (car_times >= times[0]) & (car_times <= times[-1])
    car_times, car_values = car_times[placed], car_values[placed]
    gap_distances = tuple(
        (float(np.interp(start, times, distance)), float(np.interp(end, times, distance)))
        for start, end in sorted(car_gaps + position_gaps)
    )

    car_distance: FloatArray = np.interp(car_times, times, distance)
    measured = LapSeries(
        distance=car_distance,
        speed=car_values[:, 0] / KMH_PER_METER_PER_SECOND,
        throttle=car_values[:, 1] / PERCENT,
        brake=car_values[:, 2] > BRAKE_THRESHOLD_PERCENT,
        gear=car_values[:, 3].astype(np.int64),
        interpolated=_inside(car_distance, gap_distances),
    )
    line_steps = np.roll(minimum_curvature_line, -1, axis=0) - minimum_curvature_line
    line_length = float(np.linalg.norm(line_steps, axis=1).sum())
    lag, residual = _time_lag(car_times, measured.speed, times, distance, duration)
    check = DistanceCheck(
        integrated_speed=_integrated(car_times, measured.speed, duration),
        centerline=lap_track.length,
        minimum_curvature_line=line_length,
        closure_error=float(np.interp(duration, times, distance)) - lap_track.length,
        time_lag=lag,
        time_lag_residual=residual,
    )
    return ReferenceLap(
        season=event.season,
        local_date=selected.start.astimezone(event.local_time).date(),
        session=event.session,
        compound=selected.compound,
        lap_time=duration,
        sector_times=selected.sectors,
        track=lap_track,
        minimum_curvature_line=minimum_curvature_line,
        measured=measured,
        gap_distances=gap_distances,
        air_pressure=float(np.median([row.pressure for row in weather])) * PASCALS_PER_MILLIBAR,
        air_temperature=float(np.median([row.air_temperature for row in weather])) + KELVIN_AT_ZERO_CELSIUS,
        alignment=quality,
        distance_check=check,
    )


def _inside(distance: FloatArray, intervals: Sequence[tuple[float, float]]) -> NDArray[np.bool_]:
    inside = np.zeros(len(distance), dtype=np.bool_)
    for start, end in intervals:
        inside |= (distance > start) & (distance < end)
    return inside


def _car_series(start: datetime, rows: Sequence[CarDataRow]) -> _Series:
    ordered = sorted(rows, key=lambda row: row.date)
    return _series(
        [seconds_between(start, row.date) for row in ordered],
        [(row.speed, row.throttle, row.brake, row.n_gear) for row in ordered],
        "car data",
    )


def _position_series(start: datetime, rows: Sequence[LocationRow]) -> _Series:
    ordered = sorted(rows, key=lambda row: row.date)
    positions = _series(
        [seconds_between(start, row.date) for row in ordered],
        [(row.x, row.y) for row in ordered],
        "position",
    )
    return _Series(positions.times, positions.values * METERS_PER_POSITION_UNIT)


def _series(times: list[float], values: Sequence[tuple[float, ...]], name: str) -> _Series:
    stamps = np.array(times, dtype=np.float64)
    if (np.diff(stamps) <= 0).any():
        raise ReferenceLapError("repeated_instant", f"the {name} has two samples of the same instant")
    return _Series(stamps, np.array(values, dtype=np.float64))


def _quality(track: Track, aligned: FloatArray) -> AlignmentQuality:
    projection = track.project(aligned)
    offset = np.abs(projection.offset)
    return AlignmentQuality(
        median_offset=float(np.median(offset)),
        offset_percentile_95=float(np.percentile(offset, 95)),
        outside_fraction=float(np.mean(offset > track.width_at(projection.distance, projection.offset))),
    )


def _distances(track: Track, transform: RigidTransform, positions: _Series) -> tuple[Track, FloatArray]:
    aligned = transform.apply(positions.values)
    start_point: FloatArray = np.array([[np.interp(0.0, positions.times, aligned[:, axis]) for axis in (0, 1)]])
    lap_track = track.started_at(float(track.project(start_point).distance[0]))
    anchor = int(np.abs(positions.times).argmin())
    distance = lap_track.follow(aligned, anchor=anchor, window=SEARCH_WINDOW_METERS).distance
    steps = np.diff(distance)
    if (steps <= 0).any():
        first = int(np.flatnonzero(steps <= 0)[0])
        raise ReferenceLapError(
            "distance_not_increasing",
            f"{int((steps <= 0).sum())} position samples do not advance along the centerline, "
            f"the first at {positions.times[first + 1]:.2f} s of the lap with a step of {steps[first]:.2f} m",
        )
    return lap_track, distance


def _integrated(times: FloatArray, speed: FloatArray, duration: float) -> float:
    inside = times[(times > 0) & (times < duration)]
    instants = np.concatenate(([0.0], inside, [duration]))
    return float(np.trapezoid(np.interp(instants, times, speed), instants))


def _time_lag(
    car_times: FloatArray,
    speed: FloatArray,
    position_times: FloatArray,
    distance: FloatArray,
    duration: float,
) -> tuple[float, float]:
    travelled: FloatArray = np.concatenate(([0.0], np.cumsum((speed[1:] + speed[:-1]) / 2 * np.diff(car_times))))
    inside = (position_times >= LAG_LIMIT_SECONDS) & (position_times <= duration - LAG_LIMIT_SECONDS)
    moments, along = position_times[inside], distance[inside]
    limit = round(LAG_LIMIT_SECONDS / LAG_STEP_SECONDS)
    best = (0.0, math.inf)
    for step in range(-limit, limit + 1):
        lag = step * LAG_STEP_SECONDS
        expected = np.interp(moments - lag, car_times, travelled)
        scale, origin = np.polyfit(expected, along, 1)
        residual = float(np.std(along - (scale * expected + origin)))
        if residual < best[1]:
            best = (round(lag, 2), residual)
    return best
