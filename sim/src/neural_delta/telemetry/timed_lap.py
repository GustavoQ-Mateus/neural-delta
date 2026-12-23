import math
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import datetime

import numpy as np
from numpy.typing import NDArray

from neural_delta.telemetry.alignment import RigidTransform
from neural_delta.telemetry.openf1 import CarDataRow, LocationRow, seconds_between
from neural_delta.track.track import FloatArray, Track

MARKED_GAP_SECONDS = 0.5
GAP_DECIMALS = 3
SEARCH_WINDOW_METERS = 150.0
METERS_PER_POSITION_UNIT = 0.1
KMH_PER_METER_PER_SECOND = 3.6
PERCENT = 100.0
BRAKE_THRESHOLD_PERCENT = 50.0
INTEGRATION_STEP_SECONDS = 0.001


class LapRefusedError(Exception):
    def __init__(self, code: str, reason: str) -> None:
        super().__init__(f"lap refused: {reason}")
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


@dataclass(frozen=True, slots=True, eq=False)
class Timeline:
    times: FloatArray
    distance: FloatArray

    def time_at(self, distance: FloatArray) -> FloatArray:
        return np.interp(distance, self.distance, self.times)

    def distance_at(self, times: FloatArray) -> FloatArray:
        return np.interp(times, self.times, self.distance)


@dataclass(frozen=True, slots=True, eq=False)
class Odometer:
    times: FloatArray
    driven: FloatArray

    @property
    def total(self) -> float:
        return float(self.driven[-1])

    def driven_at(self, times: FloatArray) -> FloatArray:
        return np.interp(times, self.times, self.driven)

    def time_at(self, driven: FloatArray) -> FloatArray:
        return np.interp(driven, self.driven, self.times)


@dataclass(frozen=True, slots=True, eq=False)
class Samples:
    times: FloatArray
    values: FloatArray

    def bracketing(self, first_instant: float, last_instant: float) -> Samples:
        first = max(int(np.searchsorted(self.times, first_instant, side="right")) - 1, 0)
        last = min(int(np.searchsorted(self.times, last_instant, side="left")) + 1, len(self.times))
        return Samples(self.times[first:last], self.values[first:last])


def car_samples(start: datetime, rows: Sequence[CarDataRow]) -> Samples:
    ordered = sorted(rows, key=lambda row: row.date)
    return _samples(
        [seconds_between(start, row.date) for row in ordered],
        [(row.speed, row.throttle, row.brake, row.n_gear) for row in ordered],
        "car data",
    )


def position_samples(start: datetime, rows: Sequence[LocationRow]) -> Samples:
    ordered = sorted(rows, key=lambda row: row.date)
    positions = _samples(
        [seconds_between(start, row.date) for row in ordered],
        [(row.x, row.y) for row in ordered],
        "position",
    )
    return Samples(positions.times, positions.values * METERS_PER_POSITION_UNIT)


def marked_gaps(times: FloatArray, duration: float, name: str, refused_above: float) -> list[tuple[float, float]]:
    if len(times) < 2 or times[0] > 0 or times[-1] < duration:
        raise LapRefusedError("lap_not_covered", f"the {name} samples do not cover the whole lap")
    marked: list[tuple[float, float]] = []
    for start, end in zip(times[:-1], times[1:], strict=True):
        gap = round(float(end - start), GAP_DECIMALS)
        if end <= 0 or start >= duration or gap <= MARKED_GAP_SECONDS:
            continue
        if gap > refused_above:
            where = f"a gap of {gap} s at {float(start):.1f} s of the lap"
            raise LapRefusedError("telemetry_gap", f"the {name} has {where}, above {refused_above} s")
        marked.append((float(start), float(end)))
    return marked


def odometer(times: FloatArray, speed: FloatArray, start: float, duration: float) -> Odometer:
    instants = np.linspace(start, start + duration, math.ceil(duration / INTEGRATION_STEP_SECONDS) + 1)
    values = np.interp(instants, times, speed)
    steps = (values[1:] + values[:-1]) / 2 * np.diff(instants)
    return Odometer(instants, np.concatenate(([0.0], np.cumsum(steps))))


def follow_positions(track: Track, transform: RigidTransform, positions: Samples) -> Timeline:
    distance = _followed(track, transform, positions)
    steps = np.diff(distance)
    if (steps <= 0).any():
        first = int(np.flatnonzero(steps <= 0)[0])
        raise LapRefusedError(
            "distance_not_increasing",
            f"{int((steps <= 0).sum())} position samples do not advance along the centerline, "
            f"the first at {positions.times[first + 1]:.2f} s of the lap with a step of {steps[first]:.2f} m",
        )
    return Timeline(positions.times, distance)


def advancing_positions(track: Track, transform: RigidTransform, positions: Samples) -> tuple[Timeline, int]:
    distance = _followed(track, transform, positions)
    advances = np.concatenate(([True], distance[1:] > np.maximum.accumulate(distance)[:-1]))
    return Timeline(positions.times[advances], distance[advances]), int((~advances).sum())


def alignment_quality(track: Track, aligned: FloatArray) -> AlignmentQuality:
    projection = track.project(aligned)
    offset = np.abs(projection.offset)
    return AlignmentQuality(
        median_offset=float(np.median(offset)),
        offset_percentile_95=float(np.percentile(offset, 95)),
        outside_fraction=float(np.mean(offset > track.width_at(projection.distance, projection.offset))),
    )


def placed_series(
    car: Samples,
    timeline: Timeline,
    gaps: Sequence[tuple[float, float]],
) -> tuple[FloatArray, LapSeries, tuple[tuple[float, float], ...]]:
    inside = (car.times >= timeline.times[0]) & (car.times <= timeline.times[-1])
    times, values = car.times[inside], car.values[inside]
    gap_distances = tuple(
        (
            float(timeline.distance_at(np.array(start))),
            float(timeline.distance_at(np.array(end))),
        )
        for start, end in sorted(gaps)
    )
    distance = timeline.distance_at(times)
    series = _car_series(distance, values, inside_intervals(distance, gap_distances))
    return times, series, gap_distances


def sampled_at(
    car: Samples,
    instants: FloatArray,
    distance: FloatArray,
    gaps: Sequence[tuple[float, float]],
) -> LapSeries:
    nearest = np.abs(car.times[None, :] - instants[:, None]).argmin(axis=1)
    values = car.values[nearest]
    for channel in (0, 1):
        values[:, channel] = np.interp(instants, car.times, car.values[:, channel])
    return _car_series(distance, values, inside_intervals(instants, gaps))


def resampled(
    source: LapSeries,
    length: float,
    maximum_step: float,
    gap_distances: Sequence[tuple[float, float]],
) -> LapSeries:
    count = math.ceil(length / maximum_step)
    distance: FloatArray = np.arange(count, dtype=np.float64) * (length / count)
    if source.distance[0] > 0 or source.distance[-1] < distance[-1]:
        raise LapRefusedError("lap_not_covered", "the measured samples do not reach both ends of the lap")
    nearest = np.abs(source.distance[None, :] - distance[:, None]).argmin(axis=1)
    return LapSeries(
        distance=distance,
        speed=np.interp(distance, source.distance, source.speed),
        throttle=np.interp(distance, source.distance, source.throttle),
        brake=source.brake[nearest],
        gear=source.gear[nearest],
        interpolated=inside_intervals(distance, gap_distances),
    )


def inside_intervals(distance: FloatArray, intervals: Sequence[tuple[float, float]]) -> NDArray[np.bool_]:
    inside = np.zeros(len(distance), dtype=np.bool_)
    for start, end in intervals:
        inside |= (distance > start) & (distance < end)
    return inside


def _car_series(distance: FloatArray, values: FloatArray, interpolated: NDArray[np.bool_]) -> LapSeries:
    return LapSeries(
        distance=distance,
        speed=values[:, 0] / KMH_PER_METER_PER_SECOND,
        throttle=values[:, 1] / PERCENT,
        brake=values[:, 2] > BRAKE_THRESHOLD_PERCENT,
        gear=values[:, 3].astype(np.int64),
        interpolated=interpolated,
    )


def _followed(track: Track, transform: RigidTransform, positions: Samples) -> FloatArray:
    anchor = int(np.abs(positions.times).argmin())
    return track.follow(transform.apply(positions.values), anchor=anchor, window=SEARCH_WINDOW_METERS).distance


def _samples(times: list[float], values: Sequence[tuple[float, ...]], name: str) -> Samples:
    stamps = np.array(times, dtype=np.float64)
    if (np.diff(stamps) <= 0).any():
        raise LapRefusedError("repeated_instant", f"the {name} has two samples of the same instant")
    return Samples(stamps, np.array(values, dtype=np.float64))
