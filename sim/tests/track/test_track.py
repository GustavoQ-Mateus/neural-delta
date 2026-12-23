import numpy as np
import pytest
from track_cases import CIRCUMFERENCE, LEFT_WIDTH, RADIUS, RIGHT_WIDTH, circle_points, circle_track

from neural_delta.track.track import InvalidTrackError, Track

TOLERANCE = 0.005
SEARCH_WINDOW = 40.0


def test_circle_has_the_length_curvature_and_width_of_the_circle() -> None:
    track = circle_track()

    assert track.length == pytest.approx(CIRCUMFERENCE, rel=TOLERANCE)
    assert track.curvature == pytest.approx(1 / RADIUS, rel=TOLERANCE)
    assert track.track_width == pytest.approx(LEFT_WIDTH + RIGHT_WIDTH, rel=TOLERANCE)
    boundary_gap = np.linalg.norm(track.left_boundary - track.right_boundary, axis=1)
    assert boundary_gap == pytest.approx(LEFT_WIDTH + RIGHT_WIDTH, rel=TOLERANCE)
    assert track.distance[0] == 0.0
    assert np.all(np.diff(track.distance) > 0)


def test_left_boundary_of_a_counterclockwise_circle_is_the_inner_one() -> None:
    track = circle_track()

    assert np.linalg.norm(track.left_boundary, axis=1) == pytest.approx(RADIUS - LEFT_WIDTH, rel=TOLERANCE)
    assert np.linalg.norm(track.right_boundary, axis=1) == pytest.approx(RADIUS + RIGHT_WIDTH, rel=TOLERANCE)


def test_clockwise_circle_has_negative_curvature_and_the_left_boundary_outside() -> None:
    track = circle_track(clockwise=True)

    assert track.curvature == pytest.approx(-1 / RADIUS, rel=TOLERANCE)
    assert np.linalg.norm(track.left_boundary, axis=1) == pytest.approx(RADIUS + LEFT_WIDTH, rel=TOLERANCE)


def test_projection_gives_the_distance_along_the_centerline_and_the_side() -> None:
    track = circle_track()
    angles = np.array([0.5, 2.0, 5.0])
    offsets = np.array([2.0, -3.0, 0.5])
    points = circle_points(1.0, angles) * (RADIUS - offsets)[:, None]

    projection = track.project(points)

    assert projection.distance == pytest.approx(RADIUS * angles, rel=TOLERANCE)
    assert projection.offset == pytest.approx(offsets, abs=0.05)


def test_projection_uses_the_segment_and_not_the_nearest_vertex() -> None:
    track = circle_track(count=12)
    halfway = np.array([(track.centerline[0] + track.centerline[1]) / 2])

    projection = track.project(halfway)

    assert projection.distance == pytest.approx(track.distance[1] / 2)
    assert projection.offset == pytest.approx(0.0, abs=1e-9)


def test_followed_points_keep_counting_across_the_start_of_the_centerline() -> None:
    track = circle_track()
    angles = np.linspace(-0.6, 0.6, 7)

    projection = track.follow(circle_points(RADIUS, angles), anchor=3, window=SEARCH_WINDOW)

    assert projection.distance == pytest.approx(RADIUS * angles, abs=0.2)


def test_followed_points_go_past_the_full_length_without_wrapping() -> None:
    track = circle_track()
    angles = np.linspace(0.0, 2 * np.pi + 0.3, 40)

    projection = track.follow(circle_points(RADIUS, angles), anchor=0, window=SEARCH_WINDOW)

    assert projection.distance[-1] == pytest.approx(track.length + RADIUS * 0.3, abs=0.2)
    assert np.all(np.diff(projection.distance) > 0)


def test_track_started_at_a_distance_begins_there_and_keeps_length_and_curvature() -> None:
    track = circle_track()

    started = track.started_at(12.5)

    assert started.distance[0] == 0.0
    assert started.length == pytest.approx(track.length, abs=0.01)
    assert started.centerline[0] == pytest.approx(track.point_at(np.array([12.5]))[0])
    assert started.curvature == pytest.approx(1 / RADIUS, rel=TOLERANCE)
    assert len(started.centerline) == len(track.centerline) + 1


def test_track_started_at_an_existing_point_does_not_repeat_it() -> None:
    track = circle_track()

    started = track.started_at(float(track.distance[10]))

    assert len(started.centerline) == len(track.centerline)
    assert np.all(np.diff(started.distance) > 0)


def test_track_started_within_a_centimeter_of_a_point_uses_the_point() -> None:
    track = circle_track()

    started = track.started_at(float(track.distance[10]) + 0.005)

    assert started.centerline[0] == pytest.approx(track.centerline[10])
    assert len(started.centerline) == len(track.centerline)


def test_circle_boundaries_do_not_cross() -> None:
    assert circle_track().boundary_crossings() == 0


def test_boundaries_wider_than_the_radius_of_a_corner_are_reported_as_crossing() -> None:
    peanut = np.array([[0.0, 0.0], [40.0, 0.0], [40.0, 6.0], [0.0, 6.0]])
    track = Track.from_centerline(peanut, left_width=np.full(4, 8.0), right_width=np.full(4, 1.0))

    assert track.boundary_crossings() > 0


def test_largest_step_includes_the_closing_segment() -> None:
    open_square = np.array([[0.0, 0.0], [10.0, 0.0], [10.0, 10.0], [0.0, 10.0], [0.0, 5.0]])
    track = Track.from_centerline(open_square, left_width=np.ones(5), right_width=np.ones(5))

    assert track.largest_step == pytest.approx(10.0)
    assert track.length == pytest.approx(40.0)


@pytest.mark.parametrize(
    ("centerline", "width"),
    [
        (np.array([[0.0, 0.0], [1.0, 0.0]]), 1.0),
        (np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 0.0], [0.0, 1.0]]), 1.0),
        (np.array([[0.0, 0.0], [1.0, 0.0], [0.0, 1.0]]), 0.0),
        (np.array([[0.0, 0.0], [np.nan, 0.0], [0.0, 1.0]]), 1.0),
    ],
)
def test_centerline_that_does_not_describe_a_track_is_refused(centerline: np.ndarray, width: float) -> None:
    widths = np.full(len(centerline), width)

    with pytest.raises(InvalidTrackError):
        Track.from_centerline(centerline, left_width=widths, right_width=widths)
