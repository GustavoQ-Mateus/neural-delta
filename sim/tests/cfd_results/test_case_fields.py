from pathlib import Path

import numpy as np
import pytest
from cfd_cases import REFERENCE_SPEED, WAKE_X, WAKE_Y, WAKE_Z, wake_velocity, write_case, write_fields

from neural_delta.cfd_results.case_fields import read_streamlines, read_surface_pressure, read_wake
from neural_delta.cfd_results.case_output import read_case_output
from neural_delta.cfd_results.text_table import MalformedOutputError

SURFACE = np.array([[0.1, 0.2, 0.3, -1.5], [1.1, -0.2, 0.4, 0.25], [2.0, 0.0, 0.5, 1.0]])
LINES = [
    np.array([[-1.8, 0.3, 0.1, 64.0, 1.6, 0.25], [-1.7, 0.3, 0.1, 65.0, 1.5, 0.2]]),
    np.array(
        [[-1.8, -0.3, 0.2, 60.0, -1.0, 0.1], [-1.7, -0.3, 0.2, 61.0, -1.1, 0.1], [-1.6, -0.3, 0.2, 62.0, -1.2, 0.1]]
    ),
]


def case_with_fields(tmp_path: Path, **options: object) -> Path:
    case = write_case(tmp_path / "case", drag=0.9, lift=-2.2, iterations=2)
    return write_fields(case, surface=SURFACE, streamlines=LINES, **options)  # pyright: ignore[reportArgumentType]


def test_the_surface_pressure_has_one_point_and_one_coefficient_per_face(tmp_path: Path) -> None:
    surface = read_surface_pressure(case_with_fields(tmp_path))

    assert surface.points.tolist() == SURFACE[:, :3].tolist()
    assert surface.coefficient.tolist() == SURFACE[:, 3].tolist()


def test_a_surface_row_with_a_missing_value_is_refused(tmp_path: Path) -> None:
    case = case_with_fields(tmp_path)
    path = case / "postProcessing" / "surface" / "Cp_car.raw"
    path.write_text(path.read_text().rstrip("\n").rsplit(" ", 1)[0] + "\n")

    with pytest.raises(MalformedOutputError, match="Cp_car.raw"):
        read_surface_pressure(case)


def test_the_streamlines_are_grouped_by_track_with_their_points_in_order(tmp_path: Path) -> None:
    lines = read_streamlines(case_with_fields(tmp_path))

    assert [len(line.points) for line in lines] == [2, 3]
    assert lines[1].points.tolist() == LINES[1][:, :3].tolist()
    assert lines[1].velocity.tolist() == LINES[1][:, 3:].tolist()


def test_the_wake_speed_ratio_is_ordered_by_row_then_column_in_the_gltf_frame(tmp_path: Path) -> None:
    case = case_with_fields(tmp_path, shuffle_wake=True)

    wake = read_wake(case, read_case_output(case).meta)

    assert wake.speed_ratio.shape == (len(WAKE_Z), len(WAKE_Y))
    for row, z in enumerate(WAKE_Z):
        for column, y in enumerate(reversed(WAKE_Y)):
            expected = np.linalg.norm(wake_velocity(y, z)) / REFERENCE_SPEED
            assert wake.speed_ratio[row, column] == pytest.approx(expected)


def test_the_wake_plane_is_described_in_the_gltf_frame(tmp_path: Path) -> None:
    case = case_with_fields(tmp_path)

    wake = read_wake(case, read_case_output(case).meta)

    assert wake.z == pytest.approx(-WAKE_X)
    assert wake.x_range == pytest.approx((-WAKE_Y[-1], -WAKE_Y[0]))
    assert wake.y_range == pytest.approx((WAKE_Z[0], WAKE_Z[-1]))
    assert (wake.columns, wake.rows) == (len(WAKE_Y), len(WAKE_Z))


def test_a_wake_with_a_missing_point_is_refused_and_says_how_many_were_expected(tmp_path: Path) -> None:
    case = case_with_fields(tmp_path, omitted_wake_points=1)

    with pytest.raises(MalformedOutputError, match=str(len(WAKE_Y) * len(WAKE_Z))):
        read_wake(case, read_case_output(case).meta)


def test_a_wake_that_is_not_a_regular_grid_is_refused(tmp_path: Path) -> None:
    case = case_with_fields(tmp_path, wake_y_shift=0.07)

    with pytest.raises(MalformedOutputError, match="regular"):
        read_wake(case, read_case_output(case).meta)
