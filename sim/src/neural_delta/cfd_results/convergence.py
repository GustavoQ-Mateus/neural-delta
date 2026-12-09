from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

from neural_delta.cfd_results.case_output import DRAG_COLUMN, LIFT_COLUMN, CaseMeta, CaseOutput

CONVERGENCE_WINDOW = 500
RESIDUAL_LIMIT = 1e-4
COEFFICIENT_VARIATION_LIMIT = 0.01
ZERO_MEAN_TOLERANCE = 1e-12


@dataclass(frozen=True, slots=True)
class CoefficientStability:
    name: str
    mean: float
    variation: float | None


@dataclass(frozen=True, slots=True)
class ConvergenceReport:
    iterations: int
    final_residuals: Mapping[str, float]
    drag: CoefficientStability
    lift: CoefficientStability
    problems: tuple[str, ...]

    @property
    def converged(self) -> bool:
        return not self.problems


def check_convergence(output: CaseOutput) -> ConvergenceReport:
    drag = _stability(DRAG_COLUMN, output.drag)
    lift = _stability(LIFT_COLUMN, output.lift)
    final_residuals = {name: float(series[-1]) for name, series in sorted(output.residuals.items())}
    problems = (
        *_iteration_problems(output.iteration_count),
        *_residual_problems(final_residuals),
        *_coefficient_problems(drag),
        *_coefficient_problems(lift),
    )
    return ConvergenceReport(
        iterations=output.iteration_count,
        final_residuals=final_residuals,
        drag=drag,
        lift=lift,
        problems=problems,
    )


def render_convergence_report(meta: CaseMeta, report: ConvergenceReport) -> str:
    lines = [
        f"Convergence report, {meta.mode.value}, mesh {meta.mesh} ({meta.mesh_cell_count} cells), "
        f"geometry {meta.geometry_version}",
        f"Iterations: {report.iterations}, window: last {min(report.iterations, CONVERGENCE_WINDOW)}",
        f"Initial residuals at the last iteration, each must be below {RESIDUAL_LIMIT:.0e}:",
        *(f"  {name}: {value:.3e}" for name, value in report.final_residuals.items()),
        f"Coefficients over the window, variation is (max - min) / |mean| and must be below "
        f"{COEFFICIENT_VARIATION_LIMIT:.0%}:",
        *(_coefficient_line(stability) for stability in (report.drag, report.lift)),
    ]
    if report.problems:
        lines += ["Problems:", *(f"  - {problem}" for problem in report.problems)]
    lines.append("NOT CONVERGED" if report.problems else "CONVERGED")
    return "\n".join(lines) + "\n"


def _stability(name: str, series: NDArray[np.float64]) -> CoefficientStability:
    window = series[-CONVERGENCE_WINDOW:]
    mean = float(window.mean())
    if abs(mean) < ZERO_MEAN_TOLERANCE:
        return CoefficientStability(name=name, mean=mean, variation=None)
    return CoefficientStability(name=name, mean=mean, variation=float((window.max() - window.min()) / abs(mean)))


def _iteration_problems(iterations: int) -> tuple[str, ...]:
    if iterations >= CONVERGENCE_WINDOW:
        return ()
    return (f"only {iterations} iterations, at least {CONVERGENCE_WINDOW} are needed",)


def _residual_problems(final_residuals: Mapping[str, float]) -> tuple[str, ...]:
    return tuple(
        f"{name} is {value:.3e}, not below {RESIDUAL_LIMIT:.0e}"
        for name, value in final_residuals.items()
        if not value < RESIDUAL_LIMIT
    )


def _coefficient_problems(stability: CoefficientStability) -> tuple[str, ...]:
    if stability.variation is None:
        return (f"{stability.name} mean is too close to zero to judge its variation",)
    if stability.variation < COEFFICIENT_VARIATION_LIMIT:
        return ()
    return (f"{stability.name} varies {stability.variation:.2%}, not below {COEFFICIENT_VARIATION_LIMIT:.0%}",)


def _coefficient_line(stability: CoefficientStability) -> str:
    variation = "undefined" if stability.variation is None else f"{stability.variation:.3%}"
    return f"  {stability.name}: mean {stability.mean:.6f}, variation {variation}"
