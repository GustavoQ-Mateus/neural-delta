from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, ValidationError

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.text_table import MalformedOutputError, read_text_table

CASE_META_FILE = Path("case-meta.json")
COEFFICIENTS_FILE = Path("postProcessing") / "forces" / "coefficient.dat"
RESIDUALS_FILE = Path("postProcessing") / "residuals" / "solverInfo.dat"
DRAG_COLUMN = "Cd"
LIFT_COLUMN = "Cl"
INITIAL_RESIDUAL_SUFFIX = "_initial"


class WakeGrid(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    x: float
    y_range: tuple[float, float]
    z_range: tuple[float, float]
    columns: int
    rows: int


class CaseMeta(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore")

    openfoam_version: str
    case_git_commit: str | None
    geometry_version: str
    regulation_edition: str
    mode: AeroMode
    mesh: str
    mesh_cell_count: int
    iterations: int
    cores: int
    reference_speed: float
    reference_area: float
    air_density: float
    stl_sha256: str
    wake_grid: WakeGrid
    mesh_settings: dict[str, int | float | str | list[int]]


@dataclass(frozen=True, slots=True)
class CaseOutput:
    meta: CaseMeta
    drag: NDArray[np.float64]
    lift: NDArray[np.float64]
    residuals: Mapping[str, NDArray[np.float64]]

    @property
    def iteration_count(self) -> int:
        return len(self.drag)


def read_case_output(directory: Path) -> CaseOutput:
    coefficients = read_text_table(directory / COEFFICIENTS_FILE)
    solver_info = read_text_table(directory / RESIDUALS_FILE)
    residuals = {
        name: solver_info.numbers(name) for name in solver_info.columns if name.endswith(INITIAL_RESIDUAL_SUFFIX)
    }
    output = CaseOutput(
        meta=_read_meta(directory / CASE_META_FILE),
        drag=coefficients.numbers(DRAG_COLUMN),
        lift=coefficients.numbers(LIFT_COLUMN),
        residuals=residuals,
    )
    if any(len(series) != output.iteration_count for series in (output.lift, *residuals.values())):
        raise MalformedOutputError(directory, "forces and residuals do not have the same iterations")
    return output


def _read_meta(path: Path) -> CaseMeta:
    try:
        return CaseMeta.model_validate_json(path.read_bytes())
    except FileNotFoundError:
        raise MalformedOutputError(path, "file not found") from None
    except ValidationError as error:
        problems = "; ".join(
            f"{'.'.join(str(part) for part in detail['loc'])}: {detail['msg']}" for detail in error.errors()
        )
        raise MalformedOutputError(path, problems) from None
