from dataclasses import dataclass
from typing import Self

import numpy as np
from numpy.typing import NDArray

MINIMUM_POINT_COUNT = 3
SAME_POINT_DISTANCE = 1e-6
SNAPPED_ORIGIN_DISTANCE = 0.01

type FloatArray = NDArray[np.float64]


class InvalidTrackError(ValueError):
    pass


@dataclass(frozen=True, slots=True, eq=False)
class Projection:
    distance: FloatArray
    offset: FloatArray


@dataclass(frozen=True, slots=True, eq=False)
class Track:
    centerline: FloatArray
    left_width: FloatArray
    right_width: FloatArray
    left_boundary: FloatArray
    right_boundary: FloatArray
    curvature: FloatArray

    @classmethod
    def from_centerline(cls, centerline: FloatArray, *, left_width: FloatArray, right_width: FloatArray) -> Self:
        _require_valid(centerline, left_width, right_width)
        normals = _left_normals(centerline)
        return cls(
            centerline=centerline,
            left_width=left_width,
            right_width=right_width,
            left_boundary=centerline + normals * left_width[:, None],
            right_boundary=centerline - normals * right_width[:, None],
            curvature=closed_curvature(centerline),
        )

    @property
    def distance(self) -> FloatArray:
        return np.concatenate(([0.0], np.cumsum(_step_lengths(self.centerline))[:-1]))

    @property
    def length(self) -> float:
        return float(_step_lengths(self.centerline).sum())

    @property
    def largest_step(self) -> float:
        return float(_step_lengths(self.centerline).max())

    @property
    def track_width(self) -> FloatArray:
        return self.left_width + self.right_width

    def point_at(self, distance: FloatArray) -> FloatArray:
        return self._interpolate(self.centerline, distance)

    def width_at(self, distance: FloatArray, offset: FloatArray) -> FloatArray:
        left = self._interpolate(self.left_width, distance)
        right = self._interpolate(self.right_width, distance)
        return np.where(offset >= 0, left, right)

    def project(self, points: FloatArray, *, around: float | None = None, within: float | None = None) -> Projection:
        steps = np.roll(self.centerline, -1, axis=0) - self.centerline
        lengths = np.linalg.norm(steps, axis=1)
        starts_at = self.distance
        segments = np.arange(len(self.centerline))
        if around is not None and within is not None:
            middle = starts_at + lengths / 2
            segments = segments[np.abs(_wrapped(middle - around, self.length)) <= within + lengths / 2]
        relative = points[:, None, :] - self.centerline[segments]
        fraction = np.clip((relative * steps[segments]).sum(axis=2) / lengths[segments] ** 2, 0.0, 1.0)
        separation = relative - fraction[:, :, None] * steps[segments]
        nearest = np.argmin((separation**2).sum(axis=2), axis=1)
        rows = np.arange(len(points))
        chosen = segments[nearest]
        away = separation[rows, nearest]
        side = np.sign(steps[chosen, 0] * away[:, 1] - steps[chosen, 1] * away[:, 0])
        side[side == 0] = 1.0
        return Projection(
            distance=(starts_at[chosen] + fraction[rows, nearest] * lengths[chosen]) % self.length,
            offset=side * np.linalg.norm(away, axis=1),
        )

    def follow(self, points: FloatArray, *, anchor: int, window: float) -> Projection:
        distance = np.zeros(len(points))
        offset = np.zeros(len(points))
        first = self.project(points[anchor : anchor + 1], around=0.0, within=window)
        distance[anchor] = _wrapped(first.distance, self.length)[0]
        offset[anchor] = first.offset[0]
        forwards = [(index, index - 1) for index in range(anchor + 1, len(points))]
        backwards = [(index, index + 1) for index in range(anchor - 1, -1, -1)]
        for index, previous in forwards + backwards:
            found = self.project(points[index : index + 1], around=distance[previous], within=window)
            distance[index] = distance[previous] + _wrapped(found.distance - distance[previous], self.length)[0]
            offset[index] = found.offset[0]
        return Projection(distance=distance, offset=offset)

    def started_at(self, origin: float) -> Self:
        origin %= self.length
        distance = self.distance
        following = int(np.searchsorted(distance, origin))
        existing = np.flatnonzero(np.abs(_wrapped(distance - origin, self.length)) < SNAPPED_ORIGIN_DISTANCE)

        def rolled(values: FloatArray) -> FloatArray:
            if existing.size:
                return np.roll(values, -int(existing[0]), axis=0)
            inserted = self._interpolate(values, np.array([origin]))
            return np.roll(np.insert(values, following, inserted, axis=0), -following, axis=0)

        return type(self)(
            centerline=rolled(self.centerline),
            left_width=rolled(self.left_width),
            right_width=rolled(self.right_width),
            left_boundary=rolled(self.left_boundary),
            right_boundary=rolled(self.right_boundary),
            curvature=rolled(self.curvature),
        )

    def boundary_crossings(self) -> int:
        left, right = self.left_boundary, self.right_boundary
        between = int(_crossing_segments(left, right).sum())
        within = sum(int(np.triu(_crossing_segments(side, side), k=2).sum()) for side in (left, right))
        return between + within

    def _interpolate(self, values: FloatArray, distance: FloatArray) -> FloatArray:
        along, length = self.distance, self.length
        if values.ndim == 1:
            return np.interp(distance, along, values, period=length)
        result = np.empty((len(distance), values.shape[1]))
        for column in range(values.shape[1]):
            result[:, column] = np.interp(distance, along, values[:, column], period=length)
        return result


def closed_curvature(points: FloatArray) -> FloatArray:
    incoming = points - np.roll(points, 1, axis=0)
    outgoing = np.roll(points, -1, axis=0) - points
    across = incoming + outgoing
    turn = incoming[:, 0] * outgoing[:, 1] - incoming[:, 1] * outgoing[:, 0]
    sides = np.linalg.norm(incoming, axis=1) * np.linalg.norm(outgoing, axis=1) * np.linalg.norm(across, axis=1)
    return 2 * turn / sides


def _require_valid(centerline: FloatArray, left_width: FloatArray, right_width: FloatArray) -> None:
    if centerline.ndim != 2 or centerline.shape[1] != 2 or len(centerline) < MINIMUM_POINT_COUNT:
        raise InvalidTrackError("the centerline needs at least three points with x and y")
    if left_width.shape != (len(centerline),) or right_width.shape != (len(centerline),):
        raise InvalidTrackError("every centerline point needs a width on each side")
    if not all(np.isfinite(values).all() for values in (centerline, left_width, right_width)):
        raise InvalidTrackError("the centerline and the widths must be finite numbers")
    if (left_width <= 0).any() or (right_width <= 0).any():
        raise InvalidTrackError("widths must be positive")
    if (_step_lengths(centerline) < SAME_POINT_DISTANCE).any():
        raise InvalidTrackError("the centerline repeats a point, and the first one is not repeated at the end")


def _step_lengths(points: FloatArray) -> FloatArray:
    return np.linalg.norm(np.roll(points, -1, axis=0) - points, axis=1)


def _left_normals(centerline: FloatArray) -> FloatArray:
    tangent = np.roll(centerline, -1, axis=0) - np.roll(centerline, 1, axis=0)
    tangent /= np.linalg.norm(tangent, axis=1)[:, None]
    return np.column_stack((-tangent[:, 1], tangent[:, 0]))


def _wrapped(difference: FloatArray, length: float) -> FloatArray:
    return (difference + length / 2) % length - length / 2


def _crossing_segments(first: FloatArray, second: FloatArray) -> NDArray[np.bool_]:
    start, end = first[:, None, :], np.roll(first, -1, axis=0)[:, None, :]
    other_start, other_end = second[None, :, :], np.roll(second, -1, axis=0)[None, :, :]

    def turn(origin: FloatArray, along: FloatArray, point: FloatArray) -> FloatArray:
        edge, reach = along - origin, point - origin
        return edge[..., 0] * reach[..., 1] - edge[..., 1] * reach[..., 0]

    splits_second = turn(start, end, other_start) * turn(start, end, other_end) < 0
    splits_first = turn(other_start, other_end, start) * turn(other_start, other_end, end) < 0
    return splits_second & splits_first
