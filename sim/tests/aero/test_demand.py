import numpy as np
import pytest
from numpy.typing import NDArray

from neural_delta.aero.demand import (
    STANDARD_GRAVITY,
    AeroDemand,
    AeroDemandError,
    aero_demand,
    dry_air_density,
)
from neural_delta.aero.force_model import AeroCoefficients, AeroForceModel
from neural_delta.track.track import Track

RADIUS = 100.0
SPEED = 50.0
MASS = 800.0
FORCE_MODEL = AeroForceModel(
    reference_area=2.0,
    air_density=1.2,
    corner_mode=AeroCoefficients(lift_coefficient=-1.0, drag_coefficient=1.0),
    straight_mode=AeroCoefficients(lift_coefficient=-0.5, drag_coefficient=0.8),
)


def track_of(points: NDArray[np.float64]) -> Track:
    widths = np.full(len(points), 6.0)
    return Track.from_centerline(points, left_width=widths, right_width=widths)


def circle(count: int = 126) -> NDArray[np.float64]:
    angles = np.linspace(0.0, 2 * np.pi, count, endpoint=False)
    return RADIUS * np.column_stack((np.cos(angles), np.sin(angles)))


def stadium() -> NDArray[np.float64]:
    straight = np.arange(0.0, 300.0, 5.0)
    turn = np.linspace(-np.pi / 2, np.pi / 2, 32, endpoint=False)
    lower = np.column_stack((straight, np.full(len(straight), -50.0)))
    right = np.column_stack((300.0 + 50.0 * np.cos(turn), 50.0 * np.sin(turn)))
    upper = np.column_stack((300.0 - straight, np.full(len(straight), 50.0)))
    left = np.column_stack((-50.0 * np.cos(turn), -50.0 * np.sin(turn)))
    return np.vstack((lower, right, upper, left))


def demand(track: Track, *, speed: float = SPEED, gaps: tuple[tuple[float, float], ...] = ()) -> AeroDemand:
    distance = np.linspace(-20.0, track.length + 20.0, 500)
    return aero_demand(
        track,
        track.centerline,
        measured_distance=distance,
        measured_speed=np.full(len(distance), speed),
        gap_distances=gaps,
        force_model=FORCE_MODEL,
        mass=MASS,
        reference_downforce_area=4.0,
    )


def test_circle_matches_the_calculation_made_by_hand() -> None:
    result = demand(track_of(circle()))

    dynamic_pressure = 0.5 * 1.2 * SPEED**2
    downforce = dynamic_pressure * 2.0 * 1.0
    lateral = SPEED**2 / RADIUS
    friction = MASS * lateral / (MASS * STANDARD_GRAVITY + downforce)
    (corner,) = result.corners
    assert dynamic_pressure == 1500.0 and downforce == 3000.0 and lateral == 25.0
    assert friction == pytest.approx(1.84411, abs=1e-5)
    assert corner.required_friction == pytest.approx(friction, rel=0.005)
    assert corner.lateral_acceleration == pytest.approx(lateral, rel=0.005)
    assert corner.radius == pytest.approx(RADIUS, rel=0.005)
    assert corner.downforce == pytest.approx(downforce)
    assert corner.speed == pytest.approx(SPEED)
    assert corner.reference_downforce == pytest.approx(dynamic_pressure * 4.0)
    assert corner.reference_required_friction == pytest.approx(
        MASS * lateral / (MASS * STANDARD_GRAVITY + 6000.0), rel=0.005
    )
    assert corner.friction_by_smoothing == pytest.approx((friction, friction), rel=0.005)


def test_straight_reports_the_drag_power_of_the_straight_mode_at_the_highest_speed() -> None:
    straight = demand(track_of(circle())).straight

    assert straight.speed == SPEED
    assert straight.drag == pytest.approx(1500.0 * 2.0 * 0.8)
    assert straight.power == pytest.approx(2400.0 * SPEED)


def test_only_the_stretches_above_the_lateral_acceleration_limit_are_corners() -> None:
    track = track_of(stadium())

    corners = demand(track).corners

    assert len(corners) == 2
    for corner in corners:
        assert corner.radius == pytest.approx(50.0, rel=0.02)
        assert (corner.end - corner.start) % track.length == pytest.approx(np.pi * 50.0, rel=0.2)


def test_tight_bends_taken_slowly_are_not_corners() -> None:
    result = demand(track_of(stadium()), speed=20.0)

    assert result.corners == ()
    assert result.highest_friction_outside_corners == pytest.approx(
        MASS * 20.0**2 / 50.0 / (MASS * STANDARD_GRAVITY + 0.5 * 1.2 * 20.0**2 * 2.0), rel=0.02
    )


def test_friction_at_the_slowest_point_of_the_corner_is_reported() -> None:
    track = track_of(stadium())
    distance = np.linspace(-20.0, track.length + 20.0, 4000)
    speed = np.where((distance > 320.0) & (distance < 340.0), 40.0, 50.0)

    first, _ = aero_demand(
        track,
        track.centerline,
        measured_distance=distance,
        measured_speed=speed,
        gap_distances=(),
        force_model=FORCE_MODEL,
        mass=MASS,
        reference_downforce_area=4.0,
    ).corners

    assert first.slowest_speed == pytest.approx(40.0)
    assert first.speed == pytest.approx(50.0)
    assert first.slowest_required_friction < first.required_friction


def test_smoothing_windows_are_the_ones_really_applied() -> None:
    result = demand(track_of(circle()))

    assert result.smoothing_window == pytest.approx(21.0, abs=0.1)
    assert result.other_smoothing_windows == pytest.approx((11.0, 43.0), abs=0.1)


def test_corner_over_a_gap_of_the_telemetry_is_flagged() -> None:
    first, second = demand(track_of(stadium()), gaps=((320.0, 340.0),)).corners

    assert first.interpolated
    assert not second.interpolated


def test_speed_of_each_corner_comes_from_its_place_on_the_centerline() -> None:
    track = track_of(stadium())
    distance = np.linspace(-20.0, track.length + 20.0, 2000)
    speed = np.where(distance < track.length / 2, 40.0, 60.0)

    result = aero_demand(
        track,
        track.centerline,
        measured_distance=distance,
        measured_speed=speed,
        gap_distances=(),
        force_model=FORCE_MODEL,
        mass=MASS,
        reference_downforce_area=4.0,
    )

    assert [corner.speed for corner in result.corners] == pytest.approx([40.0, 60.0])


def test_line_that_runs_against_the_track_is_refused() -> None:
    track = track_of(circle())

    with pytest.raises(AeroDemandError, match="advance"):
        aero_demand(
            track,
            track.centerline[::-1],
            measured_distance=np.linspace(0.0, track.length, 10),
            measured_speed=np.full(10, SPEED),
            gap_distances=(),
            force_model=FORCE_MODEL,
            mass=MASS,
            reference_downforce_area=4.0,
        )


def test_corner_that_crosses_the_finish_line_is_flagged_by_a_gap_on_either_side() -> None:
    track = track_of(stadium())

    before = demand(track, gaps=((track.length - 30.0, track.length - 20.0),)).corners
    after = demand(track, gaps=((0.0, 0.0),)).corners

    assert [corner.interpolated for corner in before if corner.start > corner.end] == [True]
    assert [corner.interpolated for corner in after if corner.start > corner.end] == [True]


def test_air_density_of_dry_air_at_the_conditions_of_the_session() -> None:
    assert dry_air_density(92550.0, 293.15) == pytest.approx(1.0998, abs=1e-4)
