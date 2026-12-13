from pathlib import Path

import numpy as np
import pytest
from cfd_cases import BATCH_SIZE, CONVERGED_ITERATIONS, TRANSIENT_VALUE, alternating, by_batch, write_case
from numpy.typing import ArrayLike, NDArray

from neural_delta.cfd_results.case_output import CaseOutput, read_case_output
from neural_delta.cfd_results.convergence import (
    BATCH_COUNT,
    MINIMUM_WINDOW_ITERATIONS,
    TRANSIENT_ITERATIONS,
    check_convergence,
    render_convergence_report,
)

DRAG = 0.90
LIFT = -2.20


def output_of(
    tmp_path: Path,
    *,
    drag: ArrayLike = DRAG,
    lift: ArrayLike = LIFT,
    iterations: int = CONVERGED_ITERATIONS,
    residuals: dict[str, ArrayLike] | None = None,
) -> CaseOutput:
    return read_case_output(
        write_case(tmp_path / "case", drag=drag, lift=lift, iterations=iterations, residuals=residuals)
    )


def step(before: float, after: float) -> NDArray[np.float64]:
    return np.where(np.arange(BATCH_COUNT) < BATCH_COUNT // 2, before, after)


def problems_named(problems: tuple[str, ...], *words: str) -> list[str]:
    return [problem for problem in problems if all(word in problem for word in words)]


def test_flat_coefficients_over_the_window_converge_with_zero_uncertainty(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path))

    assert report.converged
    assert report.problems == ()
    assert report.drag.mean == pytest.approx(DRAG)
    assert report.lift.mean == pytest.approx(LIFT)
    assert report.drag.uncertainty == pytest.approx(0.0)
    assert report.lift.uncertainty == pytest.approx(0.0)


def test_the_window_of_six_thousand_iterations_has_ten_batches_of_six_hundred(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, iterations=TRANSIENT_ITERATIONS + MINIMUM_WINDOW_ITERATIONS))

    assert report.window_iterations == MINIMUM_WINDOW_ITERATIONS
    assert report.batch_size == BATCH_SIZE
    assert BATCH_SIZE >= 500


def test_the_uncertainty_is_the_standard_error_of_the_batch_means(tmp_path: Path) -> None:
    amplitude = 0.003
    drag = by_batch(alternating(DRAG, amplitude))

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=len(drag)))

    assert report.drag.mean == pytest.approx(DRAG)
    assert report.drag.uncertainty == pytest.approx(amplitude / 3)


def test_a_window_of_exactly_six_thousand_iterations_is_enough(tmp_path: Path) -> None:
    assert check_convergence(output_of(tmp_path, iterations=TRANSIENT_ITERATIONS + MINIMUM_WINDOW_ITERATIONS)).converged


def test_a_window_one_iteration_short_fails_and_says_how_many_iterations_it_has(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, iterations=TRANSIENT_ITERATIONS + MINIMUM_WINDOW_ITERATIONS - 1))

    assert not report.converged
    assert problems_named(report.problems, "5999", "6000")
    assert report.drag.uncertainty is None
    assert report.batch_size is None


def test_two_thousand_iterations_fail_for_lack_of_window_but_still_report_the_mean(tmp_path: Path) -> None:
    drag = np.concatenate([np.full(TRANSIENT_ITERATIONS, TRANSIENT_VALUE), np.full(1000, DRAG)])

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=2000))

    assert not report.converged
    assert problems_named(report.problems, "1000 iterations of window")
    assert report.drag.mean == pytest.approx(DRAG)
    assert report.drag.uncertainty is None


def test_fewer_iterations_than_the_transient_fail_without_a_window(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, iterations=300))

    assert not report.converged
    assert problems_named(report.problems, "0 iterations of window", "300")
    assert report.drag.mean == pytest.approx(DRAG)
    assert report.drag.uncertainty is None


def test_the_first_thousand_iterations_are_discarded_as_transient(tmp_path: Path) -> None:
    drag = by_batch(np.full(BATCH_COUNT, DRAG), transient=TRANSIENT_VALUE)

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=len(drag)))

    assert report.converged
    assert report.drag.mean == pytest.approx(DRAG)


def test_the_remainder_that_does_not_fill_a_batch_is_dropped_from_the_start_of_the_window(tmp_path: Path) -> None:
    remainder = 7
    drag = np.concatenate(
        [
            np.full(TRANSIENT_ITERATIONS, TRANSIENT_VALUE),
            np.full(remainder, TRANSIENT_VALUE),
            np.full(MINIMUM_WINDOW_ITERATIONS, DRAG),
        ]
    )

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=len(drag)))

    assert report.window_iterations == MINIMUM_WINDOW_ITERATIONS + remainder
    assert report.batch_size == BATCH_SIZE
    assert report.drag.mean == pytest.approx(DRAG)
    assert report.converged


def test_a_stationary_noisy_series_within_all_limits_converges(tmp_path: Path) -> None:
    drag, lift = by_batch(alternating(DRAG, 0.003)), by_batch(alternating(LIFT, 0.01))

    report = check_convergence(output_of(tmp_path, drag=drag, lift=lift, iterations=len(drag)))

    assert report.converged
    assert report.lift.uncertainty == pytest.approx(0.01 / 3)


def test_a_drift_between_the_halves_fails_the_stationarity_of_drag_and_only_that(tmp_path: Path) -> None:
    drag = by_batch(step(DRAG, DRAG + 0.01))

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=len(drag)))

    assert not report.converged
    assert len(report.problems) == 1
    assert problems_named(report.problems, "Cd", "not stationary")


def test_a_drift_between_the_halves_fails_the_stationarity_of_lift_and_only_that(tmp_path: Path) -> None:
    lift = by_batch(step(LIFT, LIFT - 0.01))

    report = check_convergence(output_of(tmp_path, lift=lift, iterations=len(lift)))

    assert not report.converged
    assert len(report.problems) == 1
    assert problems_named(report.problems, "Cl", "not stationary")


def test_a_drag_with_too_much_uncertainty_fails_and_only_that_while_the_halves_still_agree(tmp_path: Path) -> None:
    drag = by_batch(alternating(DRAG, 0.02))

    report = check_convergence(output_of(tmp_path, drag=drag, iterations=len(drag)))

    assert not report.converged
    assert len(report.problems) == 1
    assert problems_named(report.problems, "Cd", "2u")
    assert report.drag.half_difference is not None
    assert report.drag.half_difference_limit is not None
    assert report.drag.half_difference < report.drag.half_difference_limit


def test_a_lift_with_too_much_uncertainty_fails_and_only_that_while_the_halves_still_agree(tmp_path: Path) -> None:
    lift = by_batch(alternating(LIFT, 0.05))

    report = check_convergence(output_of(tmp_path, lift=lift, iterations=len(lift)))

    assert not report.converged
    assert len(report.problems) == 1
    assert problems_named(report.problems, "Cl", "2u")
    assert report.lift.half_difference is not None
    assert report.lift.half_difference_limit is not None
    assert report.lift.half_difference < report.lift.half_difference_limit


def test_the_uncertainty_of_drag_is_judged_against_half_a_percent_of_the_mean_drag(tmp_path: Path) -> None:
    just_inside = by_batch(alternating(DRAG, 0.0067))
    just_outside = by_batch(alternating(DRAG, 0.0068))

    inside = check_convergence(output_of(tmp_path / "inside", drag=just_inside, iterations=len(just_inside)))
    outside = check_convergence(output_of(tmp_path / "outside", drag=just_outside, iterations=len(just_outside)))

    assert inside.converged
    assert problems_named(outside.problems, "Cd", "2u")


def test_the_uncertainty_of_lift_is_judged_against_one_percent_of_the_mean_drag(tmp_path: Path) -> None:
    just_inside = by_batch(alternating(LIFT, 0.0134))
    just_outside = by_batch(alternating(LIFT, 0.0136))

    inside = check_convergence(output_of(tmp_path / "inside", lift=just_inside, iterations=len(just_inside)))
    outside = check_convergence(output_of(tmp_path / "outside", lift=just_outside, iterations=len(just_outside)))

    assert inside.converged
    assert problems_named(outside.problems, "Cl", "2u")


def test_a_lift_close_to_zero_is_judged_against_the_drag_and_converges(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, lift=0.0))

    assert report.converged


def test_residuals_far_above_the_old_limit_do_not_fail_the_run_and_are_reported(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, residuals={"p_initial": 1e-2}))

    assert report.converged
    assert report.residuals["p_initial"].median == pytest.approx(1e-2)
    assert report.residuals["p_initial"].late_to_early_ratio == pytest.approx(1.0)
    assert report.residuals["p_initial"].in_expected_range


def test_a_residual_that_grows_three_times_is_reported_outside_the_range_but_does_not_fail(tmp_path: Path) -> None:
    half = MINIMUM_WINDOW_ITERATIONS // 2
    pressure = np.concatenate([np.full(TRANSIENT_ITERATIONS + half, 1e-4), np.full(half, 3e-4)])

    report = check_convergence(output_of(tmp_path, residuals={"p_initial": pressure}))

    assert report.converged
    assert report.residuals["p_initial"].late_to_early_ratio == pytest.approx(3.0)
    assert not report.residuals["p_initial"].in_expected_range
    assert not problems_named(report.problems, "p_initial")


def test_a_residual_that_halves_is_on_the_edge_of_the_range_and_inside_it(tmp_path: Path) -> None:
    half = MINIMUM_WINDOW_ITERATIONS // 2
    pressure = np.concatenate([np.full(TRANSIENT_ITERATIONS + half, 4e-4), np.full(half, 2e-4)])

    report = check_convergence(output_of(tmp_path, residuals={"p_initial": pressure}))

    assert report.residuals["p_initial"].late_to_early_ratio == pytest.approx(0.5)
    assert report.residuals["p_initial"].in_expected_range


def test_the_residual_plateau_ignores_the_transient_and_uses_the_median(tmp_path: Path) -> None:
    pressure = np.concatenate(
        [np.full(TRANSIENT_ITERATIONS, 1.0), np.full(MINIMUM_WINDOW_ITERATIONS, 2e-4)],
    )
    pressure[TRANSIENT_ITERATIONS + 10] = 5.0

    report = check_convergence(output_of(tmp_path, residuals={"k_initial": pressure}))

    assert report.residuals["k_initial"].median == pytest.approx(2e-4)


def test_a_residual_ratio_is_undefined_when_the_first_half_is_zero(tmp_path: Path) -> None:
    half = MINIMUM_WINDOW_ITERATIONS // 2
    pressure = np.concatenate([np.full(TRANSIENT_ITERATIONS + half, 0.0), np.full(half, 1e-6)])

    report = check_convergence(output_of(tmp_path, residuals={"p_initial": pressure}))

    assert report.residuals["p_initial"].late_to_early_ratio is None
    assert not report.residuals["p_initial"].in_expected_range


def test_residuals_of_a_run_with_no_window_are_still_reported(tmp_path: Path) -> None:
    report = check_convergence(output_of(tmp_path, iterations=300))

    assert report.residuals["Ux_initial"].median == pytest.approx(1e-6)


def test_the_report_text_presents_the_mean_of_a_steady_solver_with_the_uncertainty_and_the_verdict(
    tmp_path: Path,
) -> None:
    output = output_of(tmp_path)

    text = render_convergence_report(output.meta, check_convergence(output))

    assert "CORNER_MODE" in text
    assert "mesh medium" in text
    assert "steady solver" in text
    assert "2u" in text
    assert "0.900000" in text
    assert "-2.200000" in text
    assert "1.000e-06" in text
    assert "Batches: 10 of 600" in text
    assert text.rstrip().endswith("CONVERGED")


def test_the_report_text_flags_a_residual_ratio_outside_the_range(tmp_path: Path) -> None:
    half = MINIMUM_WINDOW_ITERATIONS // 2
    pressure = np.concatenate([np.full(TRANSIENT_ITERATIONS + half, 1e-4), np.full(half, 3e-4)])
    output = output_of(tmp_path, residuals={"p_initial": pressure})

    text = render_convergence_report(output.meta, check_convergence(output))

    assert "p_initial: plateau 2.000e-04, ratio 3.00, outside the expected range" in text
    assert text.rstrip().endswith("CONVERGED")


def test_the_report_text_lists_each_problem_when_not_converged(tmp_path: Path) -> None:
    output = output_of(tmp_path, iterations=2000)

    text = render_convergence_report(output.meta, check_convergence(output))

    assert text.rstrip().endswith("NOT CONVERGED")
    assert "1000 iterations of window" in text
    assert "not evaluated" in text
