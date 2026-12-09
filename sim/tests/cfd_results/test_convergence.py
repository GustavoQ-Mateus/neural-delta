from pathlib import Path

import numpy as np
import pytest
from cfd_cases import write_case
from numpy.typing import ArrayLike

from neural_delta.cfd_results.case_output import CaseOutput, read_case_output
from neural_delta.cfd_results.convergence import check_convergence, render_convergence_report


def output_of(
    tmp_path: Path,
    *,
    drag: ArrayLike = 0.90,
    lift: ArrayLike = -2.20,
    iterations: int = 600,
    residuals: dict[str, ArrayLike] | None = None,
) -> CaseOutput:
    return read_case_output(
        write_case(tmp_path / "case", drag=drag, lift=lift, iterations=iterations, residuals=residuals)
    )


def test_flat_coefficients_and_small_residuals_over_the_window_converge(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path))

    assert report.converged
    assert report.problems == ()
    assert report.drag.mean == pytest.approx(0.90)
    assert report.lift.mean == pytest.approx(-2.20)


def test_exactly_five_hundred_iterations_are_enough(tmp_path: Path) -> None:
    assert check_convergence(output_of(tmp_path, iterations=500)).converged


def test_fewer_than_five_hundred_iterations_never_converge_even_when_everything_is_flat(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, iterations=300))

    assert not report.converged
    assert any("300 iterations" in problem and "500" in problem for problem in report.problems)


def test_a_residual_above_the_limit_at_the_last_iteration_fails_and_names_the_field(tmp_path: Path) -> None:
    pressure = np.full(600, 1e-6)
    pressure[-1] = 2e-4

    report = check_convergence(output_of(tmp_path, residuals={"p_initial": pressure}))

    assert not report.converged
    assert [problem for problem in report.problems if "p_initial" in problem]
    assert not [problem for problem in report.problems if "Ux_initial" in problem]


def test_a_residual_exactly_at_the_limit_is_not_below_it(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, residuals={"k_initial": 1e-4}))

    assert not report.converged


def test_a_residual_spike_before_the_last_iteration_does_not_count(tmp_path: Path) -> None:
    pressure = np.full(600, 1e-6)
    pressure[-2] = 1e-2

    assert check_convergence(output_of(tmp_path, residuals={"p_initial": pressure})).converged


def test_drag_varying_two_percent_over_the_window_fails_and_names_drag(tmp_path: Path) -> None:
    drag = np.where(np.arange(600) % 2 == 0, 0.89, 0.91)

    report = check_convergence(output_of(tmp_path, drag=drag))

    assert not report.converged
    assert [problem for problem in report.problems if problem.startswith("Cd")]
    assert not [problem for problem in report.problems if problem.startswith("Cl")]


def test_lift_varying_less_than_one_percent_converges(tmp_path: Path) -> None:
    lift = np.where(np.arange(600) % 2 == 0, -2.19, -2.21)

    report = check_convergence(output_of(tmp_path, lift=lift))

    assert report.converged
    assert report.lift.variation is not None
    assert report.lift.variation < 0.01


def test_changes_before_the_window_are_ignored_and_the_mean_is_taken_over_the_window(tmp_path: Path) -> None:
    drag = np.concatenate([np.linspace(5.0, 1.0, 100), np.full(500, 0.90)])

    report = check_convergence(output_of(tmp_path, drag=drag))

    assert report.converged
    assert report.drag.mean == pytest.approx(0.90)


def test_a_mean_close_to_zero_cannot_be_judged_and_fails_without_dividing_by_zero(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, lift=0.0))

    assert not report.converged
    assert report.lift.variation is None
    assert [problem for problem in report.problems if problem.startswith("Cl") and "zero" in problem]


def test_the_report_text_has_the_mode_the_numbers_and_the_verdict(tmp_path: Path) -> None:
    output = output_of(tmp_path)

    text = render_convergence_report(output.meta, check_convergence(output))

    assert "CORNER_MODE" in text
    assert "mesh medium" in text
    assert "0.900000" in text
    assert "-2.200000" in text
    assert "1.000e-06" in text
    assert text.rstrip().endswith("CONVERGED")


def test_the_report_text_lists_each_problem_when_not_converged(tmp_path: Path) -> None:
    output = output_of(tmp_path, iterations=300)

    text = render_convergence_report(output.meta, check_convergence(output))

    assert text.rstrip().endswith("NOT CONVERGED")
    assert "300 iterations" in text
