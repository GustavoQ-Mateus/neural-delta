from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

from neural_delta.cfd_results.case_output import CaseMeta
from neural_delta.cfd_results.text_table import MalformedOutputError

SURFACE_FILE = Path("postProcessing") / "surface" / "Cp_car.raw"
STREAMLINES_FILE = Path("postProcessing") / "streamlines" / "streamlines.csv"
WAKE_FILE = Path("postProcessing") / "wake" / "wakePlane_U.xy"
COMMENT_PREFIX = "#"
STREAMLINES_HEADER_LINES = 1
GRID_DECIMALS = 6


@dataclass(frozen=True, slots=True)
class SurfacePressure:
    points: NDArray[np.float64]
    coefficient: NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class Streamline:
    points: NDArray[np.float64]
    velocity: NDArray[np.float64]


@dataclass(frozen=True, slots=True)
class WakePlane:
    z: float
    x_range: tuple[float, float]
    y_range: tuple[float, float]
    columns: int
    rows: int
    speed_ratio: NDArray[np.float64]


def read_surface_pressure(directory: Path) -> SurfacePressure:
    table = _load(directory / SURFACE_FILE, width=4)
    return SurfacePressure(points=table[:, :3], coefficient=table[:, 3])


def read_streamlines(directory: Path) -> list[Streamline]:
    table = _load(directory / STREAMLINES_FILE, width=7, delimiter=",", skiprows=STREAMLINES_HEADER_LINES)
    table = table[np.argsort(table[:, 0], kind="stable")]
    starts = np.flatnonzero(np.diff(table[:, 0], prepend=np.nan))
    return [Streamline(points=part[:, 1:4], velocity=part[:, 4:7]) for part in np.split(table, starts[1:])]


def read_wake(directory: Path, meta: CaseMeta) -> WakePlane:
    path = directory / WAKE_FILE
    table = _load(path, width=6)
    grid = meta.wake_grid
    expected = grid.columns * grid.rows
    if len(table) != expected:
        raise MalformedOutputError(
            path, f"{len(table)} points, {expected} expected ({grid.rows} rows times {grid.columns} columns)"
        )
    if not np.allclose(table[:, 0], grid.x):
        raise MalformedOutputError(path, f"points are not all on the plane x = {grid.x}")
    gltf_x, gltf_y = -table[:, 1], table[:, 2]
    order = np.lexsort((gltf_x, gltf_y))
    columns_of_rows = gltf_x[order].reshape(grid.rows, grid.columns)
    rows_of_rows = gltf_y[order].reshape(grid.rows, grid.columns)
    regular = np.allclose(columns_of_rows, columns_of_rows[0], atol=10**-GRID_DECIMALS) and np.allclose(
        rows_of_rows, rows_of_rows[:, :1], atol=10**-GRID_DECIMALS
    )
    if not regular or len(np.unique(rows_of_rows.round(GRID_DECIMALS))) != grid.rows:
        raise MalformedOutputError(path, "points do not form a regular grid")
    speed = np.linalg.norm(table[order, 3:6], axis=1) / meta.reference_speed
    return WakePlane(
        z=-grid.x,
        x_range=(float(gltf_x.min()), float(gltf_x.max())),
        y_range=(float(gltf_y.min()), float(gltf_y.max())),
        columns=grid.columns,
        rows=grid.rows,
        speed_ratio=speed.reshape(grid.rows, grid.columns),
    )


def _load(path: Path, *, width: int, delimiter: str | None = None, skiprows: int = 0) -> NDArray[np.float64]:
    try:
        table = np.loadtxt(path, comments=COMMENT_PREFIX, delimiter=delimiter, skiprows=skiprows, ndmin=2)
    except FileNotFoundError:
        raise MalformedOutputError(path, "file not found") from None
    except ValueError as error:
        raise MalformedOutputError(path, str(error)) from None
    if table.shape[1] != width:
        raise MalformedOutputError(path, f"rows have {table.shape[1]} values, {width} expected")
    return np.asarray(table, dtype=np.float64)
