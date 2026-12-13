import math
from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from neural_delta.cfd_results.case_output import DRAG_COLUMN, LIFT_COLUMN, CaseMeta, CaseOutput

TRANSIENT_ITERATIONS = 1000
MINIMUM_WINDOW_ITERATIONS = 6000
BATCH_COUNT = 10
UNCERTAINTY_COVERAGE = 2.0
DRAG_UNCERTAINTY_LIMIT = 0.005
LIFT_UNCERTAINTY_LIMIT = 0.01
RESIDUAL_RATIO_MINIMUM = 0.5
RESIDUAL_RATIO_MAXIMUM = 2.0
ROUNDING_TOLERANCE = 1e-12
MINIMUM_RESIDUAL_SAMPLES = 2


@dataclass(frozen=True, slots=True)
class CoefficientStatistics:
    name: str
    mean: float
    uncertainty: float | None
    half_difference: float | None
    half_difference_limit: float | None


@dataclass(frozen=True, slots=True)
class ResidualPlateau:
    median: float
    late_to_early_ratio: float | None

    @property
    def in_expected_range(self) -> bool:
        ratio = self.late_to_early_ratio
        return ratio is not None and RESIDUAL_RATIO_MINIMUM <= ratio <= RESIDUAL_RATIO_MAXIMUM


@dataclass(frozen=True, slots=True)
class ConvergenceReport:
    iterations: int
    window_iterations: int
    batch_size: int | None
    drag: CoefficientStatistics
    lift: CoefficientStatistics
    residuals: Mapping[str, ResidualPlateau]
    problems: tuple[str, ...]

    @property
    def converged(self) -> bool:
        return not self.problems


def check_convergence(output: CaseOutput) -> ConvergenceReport:
    drag = _statistics(DRAG_COLUMN, output.drag)
    lift = _statistics(LIFT_COLUMN, output.lift)
    window_iterations = max(output.iteration_count - TRANSIENT_ITERATIONS, 0)
    problems = (
        *_window_problems(output.iteration_count, window_iterations),
        *_stationarity_problems(drag),
        *_stationarity_problems(lift),
        *_uncertainty_problems(drag, drag, DRAG_UNCERTAINTY_LIMIT, "of the mean Cd"),
        *_uncertainty_problems(lift, drag, LIFT_UNCERTAINTY_LIMIT, "of the mean Cd"),
    )
    return ConvergenceReport(
        iterations=output.iteration_count,
        window_iterations=window_iterations,
        batch_size=window_iterations // BATCH_COUNT if window_iterations >= MINIMUM_WINDOW_ITERATIONS else None,
        drag=drag,
        lift=lift,
        residuals={name: _plateau(series) for name, series in sorted(output.residuals.items())},
        problems=problems,
    )


def render_convergence_report(meta: CaseMeta, report: ConvergenceReport) -> str:
    lines = [
        f"Convergence report, {meta.mode.value}, mesh {meta.mesh} ({meta.mesh_cell_count} cells), "
        f"geometry {meta.geometry_version}",
        f"Iterations: {report.iterations}, the first {TRANSIENT_ITERATIONS} are discarded as transient, "
        f"window: {report.window_iterations}, at least {MINIMUM_WINDOW_ITERATIONS} are needed",
        _batch_line(report),
        "Coefficients are the average over the window of the iterations of a steady solver, not the mean of a "
        f"transient flow. u is the uncertainty of that mean by batch means, {UNCERTAINTY_COVERAGE:g}u is reported:",
        _coefficient_line(report.drag, report.drag, DRAG_UNCERTAINTY_LIMIT),
        _coefficient_line(report.lift, report.drag, LIFT_UNCERTAINTY_LIMIT),
        "Initial residuals over the window, reported only, they do not fail the run. Plateau is the median and "
        f"the ratio is the median of the last half over the first half, expected from {RESIDUAL_RATIO_MINIMUM:g} "
        f"to {RESIDUAL_RATIO_MAXIMUM:g}:",
        *(_residual_line(name, plateau) for name, plateau in report.residuals.items()),
    ]
    if report.problems:
        lines += ["Problems:", *(f"  - {problem}" for problem in report.problems)]
    lines.append("NOT CONVERGED" if report.problems else "CONVERGED")
    return "\n".join(lines) + "\n"


def _statistics(name: str, series: NDArray[np.float64]) -> CoefficientStatistics:
    window = series[TRANSIENT_ITERATIONS:]
    if len(window) < MINIMUM_WINDOW_ITERATIONS:
        return CoefficientStatistics(
            name=name,
            mean=float((window if window.size else series).mean()),
            uncertainty=None,
            half_difference=None,
            half_difference_limit=None,
        )
    batch_means = _batch_means(window)
    half = BATCH_COUNT // 2
    first, second = batch_means[:half], batch_means[half:]
    return CoefficientStatistics(
        name=name,
        mean=float(batch_means.mean()),
        uncertainty=_uncertainty(batch_means),
        half_difference=abs(float(first.mean() - second.mean())),
        half_difference_limit=UNCERTAINTY_COVERAGE * math.hypot(_uncertainty(first), _uncertainty(second)),
    )


def _batch_means(window: NDArray[np.float64]) -> NDArray[np.float64]:
    batch_size = len(window) // BATCH_COUNT
    used = window[len(window) - batch_size * BATCH_COUNT :]
    return used.reshape(BATCH_COUNT, batch_size).mean(axis=1)


def _uncertainty(batch_means: NDArray[np.float64]) -> float:
    return float(np.std(batch_means, ddof=1)) / math.sqrt(len(batch_means))


def _plateau(series: NDArray[np.float64]) -> ResidualPlateau:
    window = series[TRANSIENT_ITERATIONS:]
    if len(window) < MINIMUM_RESIDUAL_SAMPLES:
        window = series
    median = float(np.median(window))
    if len(window) < MINIMUM_RESIDUAL_SAMPLES:
        return ResidualPlateau(median=median, late_to_early_ratio=None)
    middle = len(window) // 2
    early = float(np.median(window[:middle]))
    late = float(np.median(window[middle:]))
    return ResidualPlateau(median=median, late_to_early_ratio=late / early if early > 0.0 else None)


def _window_problems(iterations: int, window_iterations: int) -> tuple[str, ...]:
    if window_iterations >= MINIMUM_WINDOW_ITERATIONS:
        return ()
    return (
        f"only {window_iterations} iterations of window after the first {TRANSIENT_ITERATIONS} of {iterations}, "
        f"at least {MINIMUM_WINDOW_ITERATIONS} are needed",
    )


def _stationarity_problems(statistics: CoefficientStatistics) -> tuple[str, ...]:
    difference, limit = statistics.half_difference, statistics.half_difference_limit
    if difference is None or limit is None or difference <= limit + ROUNDING_TOLERANCE:
        return ()
    return (
        f"{statistics.name} is not stationary, the halves of the window differ {difference:.6f}, "
        f"above the limit {limit:.6f}",
    )


def _uncertainty_problems(
    statistics: CoefficientStatistics,
    reference: CoefficientStatistics,
    limit_fraction: float,
    reference_label: str,
) -> tuple[str, ...]:
    if statistics.uncertainty is None:
        return ()
    expanded = UNCERTAINTY_COVERAGE * statistics.uncertainty
    limit = limit_fraction * abs(reference.mean)
    if expanded <= limit + ROUNDING_TOLERANCE:
        return ()
    return (
        f"{statistics.name} {UNCERTAINTY_COVERAGE:g}u is {expanded:.6f}, above {limit_fraction:.1%} "
        f"{reference_label}, {limit:.6f}",
    )


def _batch_line(report: ConvergenceReport) -> str:
    if report.batch_size is None:
        return "Batches: not evaluated, the window is too short"
    return f"Batches: {BATCH_COUNT} of {report.batch_size} iterations, the remainder is dropped from the window start"


def _coefficient_line(
    statistics: CoefficientStatistics, reference: CoefficientStatistics, limit_fraction: float
) -> str:
    head = f"  {statistics.name}: mean {statistics.mean:.6f}"
    if statistics.uncertainty is None or statistics.half_difference is None:
        return f"{head}, uncertainty and stationarity not evaluated"
    expanded = UNCERTAINTY_COVERAGE * statistics.uncertainty
    return (
        f"{head}, {UNCERTAINTY_COVERAGE:g}u {expanded:.6f} (limit {limit_fraction:.1%} of the mean Cd, "
        f"{limit_fraction * abs(reference.mean):.6f}), halves differ {statistics.half_difference:.6f} "
        f"(limit {statistics.half_difference_limit:.6f})"
    )


def _residual_line(name: str, plateau: ResidualPlateau) -> str:
    ratio = plateau.late_to_early_ratio
    if ratio is None:
        return f"  {name}: plateau {plateau.median:.3e}, ratio undefined"
    flag = "" if plateau.in_expected_range else ", outside the expected range"
    return f"  {name}: plateau {plateau.median:.3e}, ratio {ratio:.2f}{flag}"
