import numpy as np
from numpy.typing import NDArray

from neural_delta.track.track import Track

RADIUS = 100.0
LEFT_WIDTH = 4.0
RIGHT_WIDTH = 7.0
CIRCUMFERENCE = 2 * np.pi * RADIUS


def circle_points(radius: float, angles: NDArray[np.float64]) -> NDArray[np.float64]:
    return radius * np.column_stack((np.cos(angles), np.sin(angles)))


def circle_track(count: int = 126, *, clockwise: bool = False) -> Track:
    angles = np.linspace(0.0, 2 * np.pi, count, endpoint=False)
    return Track.from_centerline(
        circle_points(RADIUS, -angles if clockwise else angles),
        left_width=np.full(count, LEFT_WIDTH),
        right_width=np.full(count, RIGHT_WIDTH),
    )
