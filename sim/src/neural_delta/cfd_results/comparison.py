from dataclasses import dataclass

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_output import CaseMeta
from neural_delta.cfd_results.convergence import ZERO_MEAN_TOLERANCE, ConvergenceReport

MESH_DIFFERENCE_LIMIT = 0.05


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
class ModeComparison:
    corner: RunResult
    straight: RunResult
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
    drag_difference = _relative_difference(used.drag, finer.drag)
    lift_difference = _relative_difference(used.lift, finer.lift)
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
    problems = (
        *_not_converged(corner),
        *_not_converged(straight),
        *_mode_problem("drag", straight.drag, corner.drag),
        *_mode_problem("downforce", straight.downforce_coefficient, corner.downforce_coefficient),
    )
    return ModeComparison(corner, straight, problems)


def render_mesh_comparison(comparison: MeshComparison) -> str:
    used, finer = comparison.used, comparison.finer
    lines = [
        f"Mesh comparison, {used.meta.mode.value}, geometry {used.meta.geometry_version}, "
        f"each difference relative to the finer mesh must be at most {MESH_DIFFERENCE_LIMIT:.0%}",
        _mesh_line("used", used),
        _mesh_line("finer", finer),
        f"  Cd difference: {_percent(comparison.drag_difference)}",
        f"  Cl difference: {_percent(comparison.lift_difference)}",
    ]
    return _with_verdict(lines, comparison.problems)


def render_mode_comparison(comparison: ModeComparison) -> str:
    corner, straight = comparison.corner, comparison.straight
    lines = [
        f"Mode comparison, geometry {corner.meta.geometry_version}, mesh {corner.meta.mesh}, "
        "the straight mode must have less drag and less downforce than the corner mode",
        f"  CORNER_MODE: Cd {corner.drag:.6f}, Cl {corner.lift:.6f}, downforce coefficient "
        f"{corner.downforce_coefficient:.6f}",
        f"  STRAIGHT_MODE: Cd {straight.drag:.6f}, Cl {straight.lift:.6f}, downforce coefficient "
        f"{straight.downforce_coefficient:.6f}",
    ]
    return _with_verdict(lines, comparison.problems)


def _mesh_line(label: str, run: RunResult) -> str:
    return f"  {label} mesh {run.meta.mesh} ({run.meta.mesh_cell_count} cells): Cd {run.drag:.6f}, Cl {run.lift:.6f}"


def _require_same_geometry(first: RunResult, second: RunResult) -> None:
    if first.meta.geometry_version != second.meta.geometry_version:
        raise IncomparableRunsError(
            f"geometry versions differ, {first.meta.geometry_version} and {second.meta.geometry_version}"
        )


def _relative_difference(used: float, finer: float) -> float | None:
    if abs(finer) < ZERO_MEAN_TOLERANCE:
        return None
    return abs(used - finer) / abs(finer)


def _not_converged(run: RunResult) -> tuple[str, ...]:
    if run.report.converged:
        return ()
    return (f"the {run.meta.mode.value} run on mesh {run.meta.mesh} did not converge",)


def _mesh_problems(name: str, difference: float | None) -> tuple[str, ...]:
    if difference is None:
        return (f"{name} of the finer mesh is too close to zero to compare",)
    if difference <= MESH_DIFFERENCE_LIMIT:
        return ()
    return (f"{name} differs {difference:.2%}, above {MESH_DIFFERENCE_LIMIT:.0%}",)


def _mode_problem(name: str, straight: float, corner: float) -> tuple[str, ...]:
    if straight < corner:
        return ()
    return (f"{name} coefficient of STRAIGHT_MODE {straight:.6f} is not below CORNER_MODE {corner:.6f}",)


def _percent(difference: float | None) -> str:
    return "undefined" if difference is None else f"{difference:.3%}"


def _with_verdict(lines: list[str], problems: tuple[str, ...]) -> str:
    if problems:
        lines = [*lines, "Problems:", *(f"  - {problem}" for problem in problems)]
    return "\n".join([*lines, "FAILED" if problems else "PASSED"]) + "\n"
