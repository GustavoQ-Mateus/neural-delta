import math
from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from neural_delta.aero.force_model import AeroForceModel
from neural_delta.aero.mode import AeroMode
from neural_delta.track.track import FloatArray, Track, closed_curvature

STANDARD_GRAVITY = 9.80665
MINIMUM_CAR_MASS_WITHOUT_TYRES = 724.0
ASSUMED_TYRE_AND_FUEL_MASS = 76.0
REFERENCE_DOWNFORCE_AREA = 4.5
DRY_AIR_GAS_CONSTANT = 287.05
LINE_STEP_METERS = 1.0
CURVATURE_SMOOTHING_METERS = 21.0
SMOOTHING_SENSITIVITY_FACTORS = (0.5, 2.0)
CORNER_MINIMUM_LATERAL_ACCELERATION = 2 * STANDARD_GRAVITY
CORNER_MINIMUM_LENGTH_METERS = 20.0
LINE_SEARCH_WINDOW_METERS = 150.0


class AeroDemandError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class CornerDemand:
    start: float
    end: float
    distance: float
    speed: float
    radius: float
    lateral_acceleration: float
    downforce: float
    required_friction: float
    reference_downforce: float
    reference_required_friction: float
    friction_by_smoothing: tuple[float, ...]
    slowest_speed: float
    slowest_required_friction: float
    slowest_reference_required_friction: float
    interpolated: bool


@dataclass(frozen=True, slots=True)
class StraightDemand:
    speed: float
    drag: float
    power: float


@dataclass(frozen=True, slots=True)
class AeroDemand:
    corners: tuple[CornerDemand, ...]
    straight: StraightDemand
    highest_friction_outside_corners: float
    smoothing_window: float
    other_smoothing_windows: tuple[float, ...]


def dry_air_density(pressure: float, temperature: float) -> float:
    return pressure / (DRY_AIR_GAS_CONSTANT * temperature)


def required_friction(speed: FloatArray, curvature: FloatArray, *, mass: float, downforce: FloatArray) -> FloatArray:
    return mass * speed**2 * np.abs(curvature) / (mass * STANDARD_GRAVITY + downforce)


def aero_demand(
    track: Track,
    line: FloatArray,
    *,
    measured_distance: FloatArray,
    measured_speed: FloatArray,
    gap_distances: Sequence[tuple[float, float]],
    force_model: AeroForceModel,
    mass: float,
    reference_downforce_area: float,
) -> AeroDemand:
    along, length = _arc_length(line)
    count = math.ceil(length / LINE_STEP_METERS)
    grid: FloatArray = np.arange(count, dtype=np.float64) * (length / count)
    step = length / count
    vertex_curvature = closed_curvature(line)
    sampled: FloatArray = np.interp(grid, along, vertex_curvature, period=length)

    distance = _centerline_distance(track, line, along, length, grid)
    speed: FloatArray = np.interp(distance, measured_distance, measured_speed)
    downforce = _downforce(force_model, speed)
    reference_downforce = _dynamic_pressure(force_model, speed) * reference_downforce_area

    curvature = _smoothed(sampled, step, CURVATURE_SMOOTHING_METERS)
    friction = required_friction(speed, curvature, mass=mass, downforce=downforce)
    reference_friction = required_friction(speed, curvature, mass=mass, downforce=reference_downforce)
    other_windows = [factor * CURVATURE_SMOOTHING_METERS for factor in SMOOTHING_SENSITIVITY_FACTORS]
    alternatives = [
        required_friction(speed, _smoothed(sampled, step, window), mass=mass, downforce=downforce)
        for window in other_windows
    ]

    corners: list[CornerDemand] = []
    outside_corners = np.ones(count, dtype=np.bool_)
    for indices in _corner_ranges(speed**2 * curvature, step):
        outside_corners[indices] = False
        peak = int(indices[np.argmax(friction[indices])])
        slowest = int(indices[np.argmin(speed[indices])])
        start, end = float(distance[indices[0]]), float(distance[indices[-1]])
        corners.append(
            CornerDemand(
                start=start,
                end=end,
                distance=float(distance[peak]),
                speed=float(speed[peak]),
                radius=float(1 / abs(curvature[peak])),
                lateral_acceleration=float(speed[peak] ** 2 * abs(curvature[peak])),
                downforce=float(downforce[peak]),
                required_friction=float(friction[peak]),
                reference_downforce=float(reference_downforce[peak]),
                reference_required_friction=float(reference_friction[peak]),
                friction_by_smoothing=tuple(float(values[indices].max()) for values in alternatives),
                slowest_speed=float(speed[slowest]),
                slowest_required_friction=float(friction[slowest]),
                slowest_reference_required_friction=float(reference_friction[slowest]),
                interpolated=_overlaps(start, end, gap_distances, track.length),
            )
        )

    inside = (measured_distance >= 0) & (measured_distance < track.length)
    fastest = float(measured_speed[inside].max())
    drag = force_model.drag(fastest, AeroMode.STRAIGHT_MODE)
    return AeroDemand(
        corners=tuple(sorted(corners, key=lambda corner: corner.start)),
        straight=StraightDemand(speed=fastest, drag=drag, power=drag * fastest),
        highest_friction_outside_corners=float(friction[outside_corners].max(initial=0.0)),
        smoothing_window=_effective_window(step, CURVATURE_SMOOTHING_METERS),
        other_smoothing_windows=tuple(_effective_window(step, window) for window in other_windows),
    )


def _dynamic_pressure(force_model: AeroForceModel, speed: FloatArray) -> FloatArray:
    return np.array([force_model.dynamic_pressure(float(value)) for value in speed])


def _downforce(force_model: AeroForceModel, speed: FloatArray) -> FloatArray:
    return np.array([force_model.downforce(float(value), AeroMode.CORNER_MODE) for value in speed])


def _arc_length(line: FloatArray) -> tuple[FloatArray, float]:
    steps: FloatArray = np.linalg.norm(np.roll(line, -1, axis=0) - line, axis=1)
    along: FloatArray = np.concatenate((np.zeros(1), np.cumsum(steps)[:-1]))
    return along, float(steps.sum())


def _centerline_distance(
    track: Track,
    line: FloatArray,
    along: FloatArray,
    length: float,
    grid: FloatArray,
) -> FloatArray:
    squared: FloatArray = np.sum((line - track.centerline[:1]) ** 2, axis=1)
    anchor = int(np.argmin(squared))
    distance = track.follow(line, anchor=anchor, window=LINE_SEARCH_WINDOW_METERS).distance
    closing = distance[0] + track.length
    if (np.diff(np.append(distance, closing)) <= 0).any():
        raise AeroDemandError("the calculated line does not advance along the centerline")
    closed: FloatArray = np.append(distance, closing)
    return np.interp(grid, np.append(along, length), closed) % track.length


def _half_window_samples(step: float, window: float) -> int:
    return int(window / (2 * step))


def _effective_window(step: float, window: float) -> float:
    return (2 * _half_window_samples(step, window) + 1) * step


def _smoothed(values: FloatArray, step: float, window: float) -> FloatArray:
    half = _half_window_samples(step, window)
    if half == 0:
        return values
    padded = np.concatenate((values[-half:], values, values[:half]))
    return np.convolve(padded, np.full(2 * half + 1, 1 / (2 * half + 1)), mode="valid")


def _corner_ranges(lateral_acceleration: FloatArray, step: float) -> list[NDArray[np.int64]]:
    turning = np.abs(lateral_acceleration) >= CORNER_MINIMUM_LATERAL_ACCELERATION
    direction = np.where(turning, np.sign(lateral_acceleration), 0.0)
    changes = np.flatnonzero(direction != np.roll(direction, 1))
    count = len(lateral_acceleration)
    if not changes.size:
        return [np.arange(count)] if direction[0] else []
    ranges: list[NDArray[np.int64]] = []
    for start, end in zip(changes, np.roll(changes, -1), strict=True):
        indices = np.arange(start, end if end > start else end + count) % count
        if direction[start] and len(indices) * step >= CORNER_MINIMUM_LENGTH_METERS:
            ranges.append(indices)
    return ranges


def _overlaps(start: float, end: float, intervals: Sequence[tuple[float, float]], length: float) -> bool:
    parts = [(start, end)] if start <= end else [(start, length), (0.0, end)]
    return any(begin <= last and finish >= first for begin, finish in parts for first, last in intervals)
