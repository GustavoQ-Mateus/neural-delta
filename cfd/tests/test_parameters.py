from pathlib import Path

import pytest

from nd_cfd import parameters, settings
from nd_cfd.geometry import GeometryError, Wheel, load_geometry
from nd_cfd.parameters import Job


@pytest.mark.parametrize("lateral_axis", [-1.0, 1.0])
def test_wall_speed_on_the_ground_equals_the_air_speed_when_axle_height_differs_from_radius(
    lateral_axis: float,
) -> None:
    ground_height = -0.045
    wheel = Wheel(center=(0.0, 0.8, 0.305), radius=0.36, axis=(0.0, lateral_axis, 0.0))

    omega = parameters.wheel_omega(wheel, ground_height)

    contact_from_axle = ground_height - wheel.center[2]
    wall_speed_x = omega * wheel.axis[1] * contact_from_axle
    assert wall_speed_x == pytest.approx(settings.REFERENCE_SPEED)


def test_wheel_that_does_not_reach_the_ground_is_rejected() -> None:
    wheel = Wheel(center=(0.0, 0.8, 0.4), radius=0.36, axis=(0.0, -1.0, 0.0))

    with pytest.raises(GeometryError, match="does not touch the ground"):
        parameters.wheel_omega(wheel, ground_height=0.0)


def test_wheel_axis_without_lateral_component_is_rejected() -> None:
    wheel = Wheel(center=(0.0, 0.8, 0.3), radius=0.35, axis=(1.0, 0.0, 0.0))

    with pytest.raises(GeometryError, match="lateral"):
        parameters.wheel_omega(wheel, ground_height=0.0)


def test_domain_floor_is_the_ground_height(geometry_file: Path) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")

    minimum, _ = parameters.domain(geometry)

    assert minimum[2] == geometry.ground_height


def test_wake_grid_points_are_rows_times_columns_behind_the_car(geometry_file: Path) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    grid = parameters.wake_grid(geometry)

    points = parameters.wake_points(grid)

    assert len(points) == grid.rows * grid.columns
    assert all(point[0] > geometry.surface.maximum[0] for point in points)


def test_case_parameters_carry_reference_area_wheelbase_and_wheels(geometry_file: Path) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    job = Job(
        mode="CORNER_MODE", mesh=settings.MESH_LEVELS["standard"], cores=32, iterations=2000, checkpoint_seconds=600
    )

    text = parameters.render_case_parameters(geometry, job)

    assert "referenceArea 1.2;" in text
    assert "referenceLength 3.4;" in text
    assert "checkpointSeconds 600;" in text
    assert "wheel_rear_right\n{\n    origin (3.4 0.8 0.305);" in text


def test_fine_mesh_has_a_smaller_base_cell_than_standard_with_the_same_levels() -> None:
    standard = settings.MESH_LEVELS["standard"]
    fine = settings.MESH_LEVELS["fine"]

    assert fine.base_cell < standard.base_cell
    assert fine.surface_levels == standard.surface_levels
    assert fine.iterations == standard.iterations
