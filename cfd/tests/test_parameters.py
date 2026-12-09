from pathlib import Path

import pytest

from nd_cfd import parameters, settings
from nd_cfd.geometry import GeometryError, Wheel, load_geometry
from nd_cfd.parameters import Job


@pytest.mark.parametrize(("lateral_axis", "expected_sign"), [(-1.0, 1.0), (1.0, -1.0)])
def test_wheel_rotates_so_that_the_contact_point_follows_the_air(lateral_axis: float, expected_sign: float) -> None:
    wheel = Wheel(center=(0.0, 0.8, 0.3), radius=0.35, axis=(0.0, lateral_axis, 0.0))

    omega = parameters.wheel_omega(wheel)

    assert omega == pytest.approx(expected_sign * settings.REFERENCE_SPEED / 0.35)


def test_wheel_axis_without_lateral_component_is_rejected() -> None:
    wheel = Wheel(center=(0.0, 0.8, 0.3), radius=0.35, axis=(1.0, 0.0, 0.0))

    with pytest.raises(GeometryError):
        parameters.wheel_omega(wheel)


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
