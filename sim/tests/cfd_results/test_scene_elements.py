import numpy as np
import pytest

from neural_delta.aero.force_model import AeroCoefficients, AeroForceModel
from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_fields import Streamline, SurfacePressure
from neural_delta.cfd_results.scene_elements import (
    FORCE_CURVE_MAXIMUM_SPEED,
    FORCE_CURVE_SPEED_STEP,
    MAXIMUM_STREAMLINES,
    PRESSURE_ATTRIBUTE,
    STREAMLINE_POINT_SPACING,
    add_pressure,
    force_curve,
    pressure_per_vertex,
    reduce_streamlines,
)
from neural_delta.geometry.gltf import GltfMesh, fia_to_gltf

REFERENCE_SPEED = 70.0
WAKE_X = 4.7
MODEL = AeroForceModel(
    reference_area=1.4,
    air_density=1.2,
    corner_mode=AeroCoefficients(lift_coefficient=-2.2, drag_coefficient=0.9),
    straight_mode=AeroCoefficients(lift_coefficient=-1.6, drag_coefficient=0.7),
)


def straight_line(y: float, *, start: float = -2.0, end: float = 8.0, step: float = 0.01) -> Streamline:
    x = np.arange(start, end, step)
    points = np.stack([x, np.full_like(x, y), np.full_like(x, 0.1)], axis=1)
    velocity = np.tile([70.0, 0.0, 0.0], (len(x), 1))
    return Streamline(points=points, velocity=velocity)


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_force_curve_goes_from_zero_to_one_hundred_meters_per_second_in_steps_of_at_most_five(
    mode: AeroMode,
) -> None:
    speeds = [point.speed for point in force_curve(MODEL, mode)]

    assert speeds[0] == 0.0
    assert speeds[-1] == FORCE_CURVE_MAXIMUM_SPEED == 100.0
    assert speeds == sorted(speeds)
    assert max(later - earlier for earlier, later in zip(speeds, speeds[1:], strict=False)) <= 5.0
    assert FORCE_CURVE_SPEED_STEP <= 5.0


@pytest.mark.parametrize("mode", list(AeroMode))
def test_the_force_curve_values_come_from_the_force_model(mode: AeroMode) -> None:
    curve = force_curve(MODEL, mode)

    assert curve[0].downforce == 0.0
    assert curve[0].drag == 0.0
    for point in curve:
        assert point.downforce == pytest.approx(MODEL.downforce(point.speed, mode), abs=0.005)
        assert point.drag == pytest.approx(MODEL.drag(point.speed, mode), abs=0.005)


def test_the_force_curve_grows_with_the_square_of_the_speed() -> None:
    curve = {point.speed: point for point in force_curve(MODEL, AeroMode.CORNER_MODE)}

    assert curve[100.0].downforce == pytest.approx(4 * curve[50.0].downforce, rel=1e-4)


def test_a_streamline_is_cut_at_the_wake_plane_and_keeps_its_first_and_last_points() -> None:
    (line,) = reduce_streamlines([straight_line(0.3)], reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    points = np.array(line.points).reshape(-1, 3)
    assert points[0] == pytest.approx([-0.3, 0.1, 2.0])
    assert points[-1, 2] == pytest.approx(-WAKE_X, abs=STREAMLINE_POINT_SPACING)
    assert points[-1, 2] >= -WAKE_X


def test_the_points_of_a_streamline_are_spaced_by_at_least_the_minimum_except_the_last() -> None:
    (line,) = reduce_streamlines([straight_line(0.3)], reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    points = np.array(line.points).reshape(-1, 3)
    gaps = np.linalg.norm(np.diff(points, axis=0), axis=1)
    assert gaps[:-1].min() >= STREAMLINE_POINT_SPACING - 1e-3
    assert len(points) < 100


def test_a_streamline_has_one_speed_ratio_per_point_equal_to_the_speed_over_the_reference() -> None:
    line = straight_line(0.3)
    line.velocity[:, 0] = 35.0

    (reduced,) = reduce_streamlines([line], reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    assert len(reduced.points) == 3 * len(reduced.speed_ratio)
    assert reduced.speed_ratio == pytest.approx([0.5] * len(reduced.speed_ratio))


def test_a_streamline_that_ends_before_two_points_remain_after_the_cut_is_dropped() -> None:
    inside = straight_line(0.3)
    outside = straight_line(-0.3, start=5.0, end=8.0)

    reduced = reduce_streamlines([inside, outside], reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    assert len(reduced) == 1


def test_no_more_than_the_maximum_number_of_streamlines_is_kept_and_they_are_spread_across_the_input() -> None:
    lines = [straight_line(float(index)) for index in range(MAXIMUM_STREAMLINES * 2 + 7)]

    reduced = reduce_streamlines(lines, reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    assert len(reduced) == MAXIMUM_STREAMLINES
    first_y = [line.points[0] for line in reduced]
    assert first_y[0] == pytest.approx(0.0)
    assert first_y[-1] == pytest.approx(-float(len(lines) - 1))


def test_the_coordinates_are_rounded_to_a_millimeter() -> None:
    line = straight_line(0.123456789)

    (reduced,) = reduce_streamlines([line], reference_speed=REFERENCE_SPEED, cut_x=WAKE_X)

    assert all(round(value, 3) == value for value in reduced.points)


def test_each_vertex_takes_the_pressure_coefficient_of_the_nearest_face() -> None:
    surface = SurfacePressure(
        points=np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]),
        coefficient=np.array([-1.0, 0.5, 2.0]),
    )
    vertices = np.array([[0.1, 0.0, 0.0], [0.9, 0.1, 0.0], [0.0, 0.8, 0.1]])

    sampled = pressure_per_vertex(surface, vertices)

    assert sampled.values.tolist() == [-1.0, 0.5, 2.0]
    assert sampled.maximum_distance == pytest.approx(np.linalg.norm([0.0, 0.2, 0.1]))


def mesh_at(name: str, fia_points: list[list[float]]) -> GltfMesh:
    positions = fia_to_gltf(np.array(fia_points, dtype=np.float64)).astype(np.float32)
    return GltfMesh(
        name=name,
        positions=positions,
        normals=np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (len(positions), 1)),
        indices=np.arange(len(positions), dtype=np.uint32),
    )


def test_every_mesh_of_the_glb_gets_a_pressure_attribute_and_the_range_covers_all_of_them() -> None:
    surface = SurfacePressure(
        points=np.array([[0.0, 0.0, 0.0], [3.0, 0.0, 0.0]]),
        coefficient=np.array([-1.5, 0.75]),
    )
    meshes = [
        mesh_at("body", [[0.1, 0.0, 0.0], [0.2, 0.0, 0.0], [0.0, 0.1, 0.0]]),
        mesh_at("wheel", [[2.9, 0.0, 0.0]] * 3),
    ]

    result = add_pressure(meshes, surface)

    assert [mesh.name for mesh in result.meshes] == ["body", "wheel"]
    assert result.meshes[0].extra_attributes[PRESSURE_ATTRIBUTE].tolist() == [-1.5, -1.5, -1.5]
    assert result.meshes[1].extra_attributes[PRESSURE_ATTRIBUTE].tolist() == [0.75, 0.75, 0.75]
    assert (result.minimum, result.maximum) == (-1.5, 0.75)
    assert result.meshes[0].positions.tolist() == meshes[0].positions.tolist()
    assert result.maximum_distance == pytest.approx(0.1414213, rel=1e-3)
