import math
from collections.abc import Sequence
from dataclasses import astuple, dataclass
from datetime import date
from pathlib import Path

import numpy as np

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
)
from neural_delta.telemetry.racetrack import read_line, read_track
from neural_delta.telemetry.selection import SelectedLap, select_expected_lap
from neural_delta.telemetry.sources import Event, session_files, track_files
from neural_delta.telemetry.timed_lap import (
    AlignmentQuality,
    LapRefusedError,
    LapSeries,
    Odometer,
    Samples,
    Timeline,
    alignment_quality,
    car_samples,
    follow_positions,
    marked_gaps,
    odometer,
    placed_series,
    position_samples,
    resampled,
)
from neural_delta.track.track import FloatArray, Track

REFUSED_GAP_SECONDS = 1.0
LAG_LIMIT_SECONDS = 1.0
LAG_STEP_SECONDS = 0.01
PASCALS_PER_MILLIBAR = 100.0
KELVIN_AT_ZERO_CELSIUS = 273.15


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
    lap_number: int
    compound: str
    lap_time: float
    sector_times: tuple[float, float, float]
    track: Track
    minimum_curvature_line: FloatArray
    measured: LapSeries
    gap_distances: tuple[tuple[float, float], ...]
    air_pressure: float
    air_temperature: float
    transform: RigidTransform
    timeline: Timeline
    odometer: Odometer
    alignment: AlignmentQuality
    distance_check: DistanceCheck

    @property
    def maximum_speed(self) -> float:
        inside = (self.measured.distance >= 0) & (self.measured.distance < self.track.length)
        return float(self.measured.speed[inside].max())

    def resampled(self, maximum_step: float) -> LapSeries:
        return resampled(self.measured, self.track.length, maximum_step, self.gap_distances)

    def lap_fraction(self, distance: FloatArray) -> FloatArray:
        return self.odometer.driven_at(self.timeline.time_at(distance)) / self.odometer.total


def load_reference_lap(data_dir: Path, event: Event) -> ReferenceLap:
    track_paths, session = track_files(event), session_files(event)
    paths = (*astuple(track_paths), *astuple(session))
    stored = verified_paths(data_dir, paths)
    missing = [path for path in paths if path not in stored]
    if missing:
        raise LapRefusedError(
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
    car = car_samples(selected.start, car_data)
    positions = position_samples(selected.start, location)
    car_gaps = marked_gaps(car.times, duration, "car data", REFUSED_GAP_SECONDS)
    position_gaps = marked_gaps(positions.times, duration, "position", REFUSED_GAP_SECONDS)

    in_lap = (positions.times >= 0) & (positions.times <= duration)
    try:
        transform = align_to_track(positions.values[in_lap], track)
    except AlignmentError as error:
        raise LapRefusedError("alignment_failed", str(error)) from None
    quality = alignment_quality(track, transform.apply(positions.values[in_lap]))

    of_the_lap = car.bracketing(0.0, duration)
    covering = positions.bracketing(min(0.0, float(of_the_lap.times[0])), max(duration, float(of_the_lap.times[-1])))
    lap_track = _started_at_the_lap(track, transform, covering)
    timeline = follow_positions(lap_track, transform, covering)
    car_times, measured, gap_distances = placed_series(of_the_lap, timeline, car_gaps + position_gaps)
    line_steps = np.roll(minimum_curvature_line, -1, axis=0) - minimum_curvature_line
    line_length = float(np.linalg.norm(line_steps, axis=1).sum())
    lag, residual = _time_lag(car_times, measured.speed, timeline.times, timeline.distance, duration)
    check = DistanceCheck(
        integrated_speed=_integrated(car_times, measured.speed, duration),
        centerline=lap_track.length,
        minimum_curvature_line=line_length,
        closure_error=float(timeline.distance_at(np.array(duration))) - lap_track.length,
        time_lag=lag,
        time_lag_residual=residual,
    )
    return ReferenceLap(
        season=event.season,
        local_date=selected.start.astimezone(event.local_time).date(),
        session=event.session,
        lap_number=selected.lap_number,
        compound=selected.compound,
        lap_time=duration,
        sector_times=selected.sectors,
        track=lap_track,
        minimum_curvature_line=minimum_curvature_line,
        measured=measured,
        gap_distances=gap_distances,
        air_pressure=float(np.median([row.pressure for row in weather])) * PASCALS_PER_MILLIBAR,
        air_temperature=float(np.median([row.air_temperature for row in weather])) + KELVIN_AT_ZERO_CELSIUS,
        transform=transform,
        timeline=timeline,
        odometer=odometer(car_times, measured.speed, 0.0, duration),
        alignment=quality,
        distance_check=check,
    )


def _started_at_the_lap(track: Track, transform: RigidTransform, positions: Samples) -> Track:
    aligned = transform.apply(positions.values)
    start_point: FloatArray = np.array([[np.interp(0.0, positions.times, aligned[:, axis]) for axis in (0, 1)]])
    return track.started_at(float(track.project(start_point).distance[0]))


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
