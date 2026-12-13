from pathlib import Path

import pytest
from cfd_cases import CONVERGED_ITERATIONS, noisy, write_case
from numpy.typing import ArrayLike

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_output import read_case_output
from neural_delta.cfd_results.comparison import (
    IncomparableRunsError,
    RunResult,
    compare_meshes,
    compare_modes,
    render_mesh_comparison,
    render_mode_comparison,
)
from neural_delta.cfd_results.convergence import check_convergence


def run_of(
    tmp_path: Path,
    *,
    mode: AeroMode = AeroMode.CORNER_MODE,
    mesh: str = "medium",
    cell_count: int = 1_000_000,
    drag: ArrayLike = 0.90,
    lift: ArrayLike = -2.20,
    iterations: int = CONVERGED_ITERATIONS,
    geometry_version: str = "1.0.2",
) -> RunResult:
    directory = tmp_path / f"run-{len(list(tmp_path.iterdir()))}"
    output = read_case_output(
        write_case(
            directory,
            drag=drag,
            lift=lift,
            iterations=iterations,
            mode=mode,
            mesh=mesh,
            cell_count=cell_count,
            geometry_version=geometry_version,
        )
    )
    return RunResult(meta=output.meta, report=check_convergence(output))


def test_coefficients_that_differ_less_than_five_percent_of_the_finer_drag_pass(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, drag=0.90 * 1.04, lift=-2.20 + 0.90 * 0.04)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000)

    comparison = compare_meshes(used, finer)

    assert comparison.passed
    assert comparison.drag_difference == pytest.approx(0.04)
    assert comparison.lift_difference == pytest.approx(0.04)


@pytest.mark.parametrize(("drag", "lift", "named"), [(0.90 * 1.06, -2.20, "Cd"), (0.90, -2.20 + 0.90 * 0.06, "Cl")])
def test_a_coefficient_that_differs_more_than_five_percent_of_the_finer_drag_fails_and_names_it(
    tmp_path: Path,
    drag: float,
    lift: float,
    named: str,
) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, drag=drag, lift=lift)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000)

    comparison = compare_meshes(used, finer)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if problem.startswith(named)]


def test_the_lift_difference_is_measured_against_the_drag_and_not_against_the_lift(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, lift=-2.20 * 0.96)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000)

    comparison = compare_meshes(used, finer)

    assert comparison.lift_difference == pytest.approx(2.20 * 0.04 / 0.90)
    assert not comparison.passed
    assert [problem for problem in comparison.problems if problem.startswith("Cl")]


def test_a_lift_that_changes_a_lot_in_proportion_but_little_against_the_drag_passes(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, lift=-0.03)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000, lift=-0.07)

    comparison = compare_meshes(used, finer)

    assert comparison.passed
    assert comparison.lift_difference == pytest.approx(0.04 / 0.90)


def test_the_differences_are_relative_to_the_drag_of_the_finer_mesh(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, drag=1.0522, lift=-2.20)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000, drag=1.0, lift=-2.20)

    comparison = compare_meshes(used, finer)

    assert comparison.drag_difference == pytest.approx(0.0522)
    assert comparison.lift_difference == pytest.approx(0.0)
    assert not comparison.passed


def test_a_finer_mesh_with_a_drag_close_to_zero_cannot_be_compared(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000, drag=0.0)

    comparison = compare_meshes(used, finer)

    assert not comparison.passed
    assert comparison.drag_difference is None
    assert comparison.lift_difference is None
    assert [problem for problem in comparison.problems if "too close to zero" in problem]


def test_a_run_that_did_not_converge_fails_the_mesh_comparison_and_says_which(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, iterations=300)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000)

    comparison = compare_meshes(used, finer)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "medium" in problem and "converge" in problem]


def test_the_finer_mesh_must_have_more_cells(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=4_000_000)
    finer = run_of(tmp_path, mesh="fine", cell_count=1_000_000)

    with pytest.raises(IncomparableRunsError, match="cells"):
        compare_meshes(used, finer)


def test_runs_of_different_modes_cannot_be_compared_as_meshes(tmp_path: Path) -> None:
    used = run_of(tmp_path, mode=AeroMode.CORNER_MODE, cell_count=1_000_000)
    finer = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, mesh="fine", cell_count=4_000_000)

    with pytest.raises(IncomparableRunsError, match="mode"):
        compare_meshes(used, finer)


def test_the_straight_mode_with_less_drag_and_less_downforce_passes(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-1.60)

    comparison = compare_modes(corner, straight)

    assert comparison.passed
    assert comparison.corner.downforce_coefficient == pytest.approx(2.20)
    assert comparison.straight.downforce_coefficient == pytest.approx(1.60)
    assert comparison.drag.difference == pytest.approx(0.20)
    assert comparison.downforce.difference == pytest.approx(0.60)


def test_a_difference_above_twice_the_combined_uncertainty_passes(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=noisy(0.90, 0.003), lift=noisy(-2.20, 0.01))
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=noisy(0.895, 0.003), lift=noisy(-2.19, 0.01))

    comparison = compare_modes(corner, straight)

    assert comparison.passed
    assert comparison.drag.threshold == pytest.approx(2 * (0.003 / 3) * 2**0.5)
    assert comparison.downforce.threshold == pytest.approx(2 * (0.01 / 3) * 2**0.5)


def test_a_drag_difference_inside_the_combined_uncertainty_fails_and_names_drag(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=noisy(0.90, 0.003), lift=noisy(-2.20, 0.01))
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=noisy(0.898, 0.003), lift=noisy(-1.60, 0.01))

    comparison = compare_modes(corner, straight)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "drag" in problem]
    assert not [problem for problem in comparison.problems if "downforce" in problem]


def test_a_downforce_difference_inside_the_combined_uncertainty_fails_and_names_downforce(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=noisy(0.90, 0.003), lift=noisy(-2.20, 0.01))
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=noisy(0.70, 0.003), lift=noisy(-2.195, 0.01))

    comparison = compare_modes(corner, straight)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "downforce" in problem]
    assert not [problem for problem in comparison.problems if "drag" in problem]


def test_a_straight_mode_with_more_drag_fails_and_names_drag(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.95, lift=-1.60)

    comparison = compare_modes(corner, straight)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "drag" in problem]
    assert not [problem for problem in comparison.problems if "downforce" in problem]


def test_a_straight_mode_with_more_downforce_fails_and_names_downforce(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-2.50)

    comparison = compare_modes(corner, straight)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "downforce" in problem]


def test_downforce_is_minus_the_lift_coefficient_also_when_both_lifts_are_positive(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=0.50)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=0.60)

    assert compare_modes(corner, straight).passed


def test_equal_drag_is_not_a_difference_above_the_threshold(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.90, lift=-1.60)

    assert not compare_modes(corner, straight).passed


def test_runs_that_did_not_converge_fail_the_mode_comparison_and_the_missing_uncertainty_is_named(
    tmp_path: Path,
) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-1.60, iterations=300)

    comparison = compare_modes(corner, straight)

    assert not comparison.passed
    assert [problem for problem in comparison.problems if "STRAIGHT_MODE" in problem and "converge" in problem]
    assert [problem for problem in comparison.problems if "no uncertainty" in problem]


def test_the_two_modes_must_come_from_the_same_geometry_and_mesh(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, mesh="medium")
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, mesh="fine")

    with pytest.raises(IncomparableRunsError, match="mesh"):
        compare_modes(corner, straight)


def test_the_comparison_texts_show_the_numbers_and_the_verdict(tmp_path: Path) -> None:
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, drag=0.90, lift=-2.20)
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, drag=0.70, lift=-1.60)
    used = run_of(tmp_path, mesh="coarse", cell_count=500_000)
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000)

    mode_text = render_mode_comparison(compare_modes(corner, straight))
    mesh_text = render_mesh_comparison(compare_meshes(used, finer))

    assert "0.900000" in mode_text
    assert "0.700000" in mode_text
    assert "threshold" in mode_text
    assert mode_text.rstrip().endswith("PASSED")
    assert "coarse" in mesh_text
    assert "fine" in mesh_text
    assert mesh_text.rstrip().endswith("PASSED")


def test_runs_of_different_geometry_versions_cannot_be_compared(tmp_path: Path) -> None:
    used = run_of(tmp_path, mesh="medium", cell_count=1_000_000, geometry_version="1.0.1")
    finer = run_of(tmp_path, mesh="fine", cell_count=4_000_000, geometry_version="1.0.2")
    corner = run_of(tmp_path, mode=AeroMode.CORNER_MODE, geometry_version="1.0.1")
    straight = run_of(tmp_path, mode=AeroMode.STRAIGHT_MODE, geometry_version="1.0.2")

    with pytest.raises(IncomparableRunsError, match="geometry"):
        compare_meshes(used, finer)
    with pytest.raises(IncomparableRunsError, match="geometry"):
        compare_modes(corner, straight)
