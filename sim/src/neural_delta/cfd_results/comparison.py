import math
from dataclasses import dataclass

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_output import CaseMeta
from neural_delta.cfd_results.convergence import UNCERTAINTY_COVERAGE, ConvergenceReport

MESH_DIFFERENCE_LIMIT = 0.05
ZERO_DRAG_TOLERANCE = 1e-12


class IncomparableRunsError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"runs cannot be compared: {reason}")
        self.reason = reason


@dataclass(frozen=True, slots=True)
class RunResult:
    meta: CaseMeta
    report: ConvergenceReport

    @property
    def drag(self) -> float:
        return self.report.drag.mean

    @property
    def lift(self) -> float:
        return self.report.lift.mean

    @property
    def downforce_coefficient(self) -> float:
        return -self.report.lift.mean

    @property
    def drag_uncertainty(self) -> float | None:
        return self.report.drag.uncertainty

    @property
    def lift_uncertainty(self) -> float | None:
        return self.report.lift.uncertainty


@dataclass(frozen=True, slots=True)
class MeshComparison:
    used: RunResult
    finer: RunResult
    drag_difference: float | None
    lift_difference: float | None
    problems: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.problems


@dataclass(frozen=True, slots=True)
class ModeDifference:
    name: str
    difference: float
    threshold: float | None


@dataclass(frozen=True, slots=True)
class ModeComparison:
    corner: RunResult
    straight: RunResult
    drag: ModeDifference
    downforce: ModeDifference
    problems: tuple[str, ...]

    @property
    def passed(self) -> bool:
        return not self.problems


def compare_meshes(used: RunResult, finer: RunResult) -> MeshComparison:
    _require_same_geometry(used, finer)
    if used.meta.mode is not finer.meta.mode:
        raise IncomparableRunsError(f"modes differ, {used.meta.mode.value} and {finer.meta.mode.value}")
    if finer.meta.mesh_cell_count <= used.meta.mesh_cell_count:
        raise IncomparableRunsError(
            f"the finer mesh has {finer.meta.mesh_cell_count} cells, not more than the {used.meta.mesh_cell_count} "
            "of the used one"
        )
    drag_difference = _difference_over_finer_drag(used.drag, finer.drag, finer.drag)
    lift_difference = _difference_over_finer_drag(used.lift, finer.lift, finer.drag)
    problems = (
        *_not_converged(used),
        *_not_converged(finer),
        *_mesh_problems("Cd", drag_difference),
        *_mesh_problems("Cl", lift_difference),
    )
    return MeshComparison(used, finer, drag_difference, lift_difference, problems)


def compare_modes(corner: RunResult, straight: RunResult) -> ModeComparison:
    _require_same_geometry(corner, straight)
    if (corner.meta.mode, straight.meta.mode) != (AeroMode.CORNER_MODE, AeroMode.STRAIGHT_MODE):
        raise IncomparableRunsError("the first run must be CORNER_MODE and the second STRAIGHT_MODE")
    if corner.meta.mesh != straight.meta.mesh:
        raise IncomparableRunsError(f"meshes differ, {corner.meta.mesh} and {straight.meta.mesh}")
    drag = _mode_difference("drag", corner.drag - straight.drag, corner.drag_uncertainty, straight.drag_uncertainty)
    downforce = _mode_difference(
        "downforce",
        corner.downforce_coefficient - straight.downforce_coefficient,
        corner.lift_uncertainty,
        straight.lift_uncertainty,
    )
    problems = (
        *_not_converged(corner),
        *_not_converged(straight),
        *_mode_problems(drag),
        *_mode_problems(downforce),
    )
    return ModeComparison(corner, straight, drag, downforce, problems)


def render_mesh_comparison(comparison: MeshComparison) -> str:
    used, finer = comparison.used, comparison.finer
    lines = [
        f"Mesh comparison, {used.meta.mode.value}, geometry {used.meta.geometry_version}, "
        f"each difference relative to the Cd of the finer mesh must be at most {MESH_DIFFERENCE_LIMIT:.0%}",
        _mesh_line("used", used),
        _mesh_line("finer", finer),
        f"  Cd difference: {_percent(comparison.drag_difference)} of the finer Cd",
        f"  Cl difference: {_percent(comparison.lift_difference)} of the finer Cd",
    ]
    return _with_verdict(lines, comparison.problems)


def render_mode_comparison(comparison: ModeComparison) -> str:
    corner, straight = comparison.corner, comparison.straight
    lines = [
        f"Mode comparison, geometry {corner.meta.geometry_version}, mesh {corner.meta.mesh}, the straight mode "
        f"must have less drag and less downforce than the corner mode, by more than {UNCERTAINTY_COVERAGE:g} "
        "* sqrt(u_corner^2 + u_straight^2)",
        f"  CORNER_MODE: Cd {corner.drag:.6f}, Cl {corner.lift:.6f}, downforce coefficient "
        f"{corner.downforce_coefficient:.6f}",
        f"  STRAIGHT_MODE: Cd {straight.drag:.6f}, Cl {straight.lift:.6f}, downforce coefficient "
        f"{straight.downforce_coefficient:.6f}",
        _difference_line(comparison.drag),
        _difference_line(comparison.downforce),
    ]
    return _with_verdict(lines, comparison.problems)


def _mesh_line(label: str, run: RunResult) -> str:
    return f"  {label} mesh {run.meta.mesh} ({run.meta.mesh_cell_count} cells): Cd {run.drag:.6f}, Cl {run.lift:.6f}"


def _require_same_geometry(first: RunResult, second: RunResult) -> None:
    if first.meta.geometry_version != second.meta.geometry_version:
        raise IncomparableRunsError(
            f"geometry versions differ, {first.meta.geometry_version} and {second.meta.geometry_version}"
        )


def _difference_over_finer_drag(used: float, finer: float, finer_drag: float) -> float | None:
    if abs(finer_drag) < ZERO_DRAG_TOLERANCE:
        return None
    return abs(used - finer) / abs(finer_drag)


def _mode_difference(
    name: str,
    difference: float,
    corner_uncertainty: float | None,
    straight_uncertainty: float | None,
) -> ModeDifference:
    if corner_uncertainty is None or straight_uncertainty is None:
        return ModeDifference(name=name, difference=difference, threshold=None)
    return ModeDifference(
        name=name,
        difference=difference,
        threshold=UNCERTAINTY_COVERAGE * math.hypot(corner_uncertainty, straight_uncertainty),
    )


def _not_converged(run: RunResult) -> tuple[str, ...]:
    if run.report.converged:
        return ()
    return (f"the {run.meta.mode.value} run on mesh {run.meta.mesh} did not converge",)


def _mesh_problems(name: str, difference: float | None) -> tuple[str, ...]:
    if difference is None:
        return (f"{name} cannot be compared, the Cd of the finer mesh is too close to zero",)
    if difference <= MESH_DIFFERENCE_LIMIT:
        return ()
    return (f"{name} differs {difference:.2%} of the finer Cd, above {MESH_DIFFERENCE_LIMIT:.0%}",)


def _mode_problems(difference: ModeDifference) -> tuple[str, ...]:
    if difference.threshold is None:
        return (f"{difference.name} cannot be compared, a run has no uncertainty",)
    if difference.difference > difference.threshold:
        return ()
    return (
        f"{difference.name} of STRAIGHT_MODE is not below CORNER_MODE by more than the threshold, the difference "
        f"is {difference.difference:.6f} and the threshold {difference.threshold:.6f}",
    )


def _difference_line(difference: ModeDifference) -> str:
    threshold = "not available" if difference.threshold is None else f"{difference.threshold:.6f}"
    return f"  {difference.name} difference: {difference.difference:.6f}, threshold {threshold}"


def _percent(difference: float | None) -> str:
    return "undefined" if difference is None else f"{difference:.3%}"


def _with_verdict(lines: list[str], problems: tuple[str, ...]) -> str:
    if problems:
        lines = [*lines, "Problems:", *(f"  - {problem}" for problem in problems)]
    return "\n".join([*lines, "FAILED" if problems else "PASSED"]) + "\n"
