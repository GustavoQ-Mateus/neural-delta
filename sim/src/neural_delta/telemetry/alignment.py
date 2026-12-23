from dataclasses import dataclass

import numpy as np
from scipy import optimize  # pyright: ignore[reportMissingTypeStubs]

from neural_delta.track.track import FloatArray, Track

START_ANGLE_COUNT = 12
RESAMPLE_STEP_METERS = 10.0
SCREENING_STRIDE = 6


class AlignmentError(Exception):
    pass


@dataclass(frozen=True, slots=True, eq=False)
class RigidTransform:
    rotation: float
    translation: FloatArray

    def apply(self, points: FloatArray) -> FloatArray:
        return points @ _rotation_matrix(self.rotation).T + self.translation


def align_to_track(positions: FloatArray, track: Track) -> RigidTransform:
    center = _evenly_spaced(positions).mean(axis=0)
    target = track.point_at(np.arange(0.0, track.length, RESAMPLE_STEP_METERS)).mean(axis=0)
    centered = positions - center

    def placed(parameters: FloatArray, points: FloatArray) -> FloatArray:
        return points @ _rotation_matrix(float(parameters[0])).T + target + parameters[1:]

    def fitted(start: FloatArray, points: FloatArray) -> tuple[float, FloatArray]:
        fit = optimize.least_squares(lambda parameters: track.project(placed(parameters, points)).offset, start)  # pyright: ignore
        cost = float(fit.cost)  # pyright: ignore
        parameters: FloatArray = np.asarray(fit.x, dtype=np.float64)  # pyright: ignore
        return cost, parameters

    screened = centered[::SCREENING_STRIDE]
    candidates = [
        fitted(np.array([angle, 0.0, 0.0]), screened)
        for angle in np.linspace(0.0, 2 * np.pi, START_ANGLE_COUNT, endpoint=False)
    ]
    forwards = [candidate for candidate in candidates if _runs_forwards(track, placed(candidate[1], screened))]
    if not forwards:
        raise AlignmentError("no rotation puts the positions on the track in driving order")
    _, parameters = fitted(min(forwards, key=lambda candidate: candidate[0])[1], centered)
    rotation = float(parameters[0] % (2 * np.pi))
    translation = target + parameters[1:] - _rotation_matrix(rotation) @ center
    return RigidTransform(rotation=rotation, translation=translation)


def _rotation_matrix(angle: float) -> FloatArray:
    cosine, sine = np.cos(angle), np.sin(angle)
    return np.array([[cosine, -sine], [sine, cosine]])


def _evenly_spaced(positions: FloatArray) -> FloatArray:
    steps: FloatArray = np.linalg.norm(np.diff(positions, axis=0), axis=1)
    along: FloatArray = np.concatenate((np.zeros(1), np.cumsum(steps)))
    wanted = np.arange(0.0, along[-1], RESAMPLE_STEP_METERS)
    result: FloatArray = np.empty((len(wanted), 2))
    for axis in range(2):
        result[:, axis] = np.interp(wanted, along, positions[:, axis])
    return result


def _runs_forwards(track: Track, points: FloatArray) -> bool:
    distance = track.project(points).distance
    progress = (np.diff(distance) + track.length / 2) % track.length - track.length / 2
    return bool(progress.sum() > 0)
