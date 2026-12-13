import json
import tarfile
from collections.abc import Mapping
from pathlib import Path

import numpy as np
from numpy.typing import ArrayLike, NDArray

from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.convergence import BATCH_COUNT, MINIMUM_WINDOW_ITERATIONS, TRANSIENT_ITERATIONS

COEFFICIENT_COLUMNS = [
    "Time",
    "Cd",
    "Cd(f)",
    "Cd(r)",
    "Cl",
    "Cl(f)",
    "Cl(r)",
    "CmPitch",
    "CmRoll",
    "CmYaw",
    "Cs",
    "Cs(f)",
    "Cs(r)",
]
SOLVED_FIELDS = ["Ux", "Uy", "Uz", "k", "omega", "p"]
CONVERGED_ITERATIONS = TRANSIENT_ITERATIONS + MINIMUM_WINDOW_ITERATIONS
BATCH_SIZE = MINIMUM_WINDOW_ITERATIONS // BATCH_COUNT
TRANSIENT_VALUE = 50.0
GEOMETRY_VERSION = "1.0.2"
CASE_COMMIT = "4de231449354fc06357b996470d84182236186af"
REFERENCE_SPEED = 70.0
STL_SHA256 = {AeroMode.CORNER_MODE: "1" * 64, AeroMode.STRAIGHT_MODE: "2" * 64}
SURFACE_POINTS = np.array([[0.0, 0.0, 0.2, -1.0], [1.0, 0.5, 0.3, 0.5], [2.0, -0.5, 0.4, 1.0], [3.0, 0.0, 0.5, -2.0]])
WAKE_X = 4.7
WAKE_Y = [-1.0, -0.5, 0.0, 0.5, 1.0]
WAKE_Z = [0.0, 0.3, 0.6, 0.9]


def series(values: ArrayLike, iterations: int) -> NDArray[np.float64]:
    array = np.asarray(values, dtype=np.float64)
    return np.full(iterations, float(array)) if array.ndim == 0 else array


def by_batch(batch_means: ArrayLike, *, transient: float = TRANSIENT_VALUE) -> NDArray[np.float64]:
    return np.concatenate([np.full(TRANSIENT_ITERATIONS, transient), np.repeat(batch_means, BATCH_SIZE)])


def alternating(centre: float, amplitude: float) -> NDArray[np.float64]:
    return centre + amplitude * np.where(np.arange(BATCH_COUNT) % 2 == 0, 1.0, -1.0)


def noisy(centre: float, amplitude: float) -> NDArray[np.float64]:
    return by_batch(alternating(centre, amplitude))


def write_case(
    directory: Path,
    *,
    drag: ArrayLike,
    lift: ArrayLike,
    iterations: int,
    residuals: Mapping[str, ArrayLike] | None = None,
    mode: AeroMode = AeroMode.CORNER_MODE,
    mesh: str = "medium",
    cell_count: int = 1_000_000,
    case_commit: str | None = CASE_COMMIT,
    geometry_version: str = GEOMETRY_VERSION,
) -> Path:
    forces = directory / "postProcessing" / "forces"
    solver = directory / "postProcessing" / "residuals"
    forces.mkdir(parents=True)
    solver.mkdir(parents=True)
    (directory / "case-meta.json").write_text(
        json.dumps(case_meta(mode, mesh, cell_count, iterations, case_commit, geometry_version), indent=2),
        encoding="utf-8",
    )
    drag_series, lift_series = series(drag, iterations), series(lift, iterations)
    (forces / "coefficient.dat").write_text(coefficient_text(drag_series, lift_series))
    (solver / "solverInfo.dat").write_text(solver_text(iterations, residuals or {}))
    return directory


def case_meta(
    mode: AeroMode, mesh: str, cell_count: int, iterations: int, case_commit: str | None, geometry_version: str
) -> dict[str, object]:
    return {
        "openfoam_version": "v2606",
        "openfoam_package": "2606.0~rc2-1",
        "base_image": "opencfd/openfoam-run:2606@sha256:" + "0" * 64,
        "case_git_commit": case_commit,
        "geometry_version": geometry_version,
        "regulation_edition": "2026-C-Iss21",
        "mode": mode.value,
        "mesh": mesh,
        "mesh_cell_count": cell_count,
        "stl_sha256": STL_SHA256[mode],
        "started_at": "2026-12-09T02:52:59Z",
        "finished_at": "2026-12-09T02:55:51Z",
        "iterations": iterations,
        "cores": 4,
        "resumed_from_iterations": [],
        "half_car": False,
        "reference_speed": 70.0,
        "reference_area": 1.365188,
        "reference_length": 3.4,
        "centre_of_rotation": [1.7, 0.0, -0.045],
        "air_density": 1.225,
        "kinematic_viscosity": 1.5e-05,
        "ground_height": -0.04,
        "wake_grid": {
            "x": WAKE_X,
            "y_range": [WAKE_Y[0], WAKE_Y[-1]],
            "z_range": [WAKE_Z[0], WAKE_Z[-1]],
            "columns": len(WAKE_Y),
            "rows": len(WAKE_Z),
        },
        "mesh_settings": {"name": mesh, "base_cell": 1.0, "surface_levels": [4, 5], "surface_layers": 1},
    }


def coefficient_text(drag: NDArray[np.float64], lift: NDArray[np.float64]) -> str:
    header = [
        "# Force and moment coefficients",
        "# dragDir       : (1.00000000e+00 0.00000000e+00 0.00000000e+00)",
        "# magUInf       : 7.00000000e+01",
        "#",
        "# " + "\t".join(f"{name:<16}" for name in COEFFICIENT_COLUMNS).removeprefix("").rstrip(),
    ]
    rows = [
        "\t".join(
            [f"{iteration + 1:<16}", *(f"{value:.8e}" for value in coefficient_row(drag[iteration], lift[iteration]))]
        )
        for iteration in range(len(drag))
    ]
    return "\n".join([*header, *rows]) + "\n"


def coefficient_row(drag: float, lift: float) -> list[float]:
    return [drag, drag / 2, drag / 2, lift, lift / 2, lift / 2, 0.2, 0.0, 0.0, 0.0, 0.0, 0.0]


def solver_text(iterations: int, residuals: Mapping[str, ArrayLike]) -> str:
    names = ["Time"]
    for field in SOLVED_FIELDS:
        names += [f"{field}_solver", f"{field}_initial", f"{field}_final", f"{field}_iters", f"{field}_converged"]
    initial = {
        f"{field}_initial": series(residuals.get(f"{field}_initial", 1e-6), iterations) for field in SOLVED_FIELDS
    }
    rows: list[str] = []
    for iteration in range(iterations):
        values = [f"{iteration + 1:<16}"]
        for field in SOLVED_FIELDS:
            values += [
                "smoothSolver",
                f"{initial[f'{field}_initial'][iteration]:.8e}",
                "1.00000000e-08",
                "3",
                "true",
            ]
        rows.append("\t".join(values))
    header = ["# Solver information", "# " + "\t".join(f"{name:<16}" for name in names)]
    return "\n".join([*header, *rows]) + "\n"


def pack(directory: Path, archive: Path) -> Path:
    with tarfile.open(archive, "w:gz") as packed:
        for path in sorted(directory.rglob("*")):
            packed.add(path, arcname=path.relative_to(directory).as_posix(), recursive=False)
    return archive


def write_result_folder(
    data_dir: Path,
    *,
    mode: AeroMode = AeroMode.CORNER_MODE,
    mesh: str = "medium",
    cell_count: int = 1_000_000,
    drag: float = 0.90,
    lift: float = -2.20,
    iterations: int = CONVERGED_ITERATIONS,
    geometry_version: str = GEOMETRY_VERSION,
    with_fields: bool = False,
) -> Path:
    case = write_case(
        data_dir.parent / "cases" / f"{mode.value}-{mesh}-{geometry_version}",
        drag=drag,
        lift=lift,
        iterations=iterations,
        mode=mode,
        mesh=mesh,
        cell_count=cell_count,
        geometry_version=geometry_version,
    )
    if with_fields:
        write_fields(case, surface=SURFACE_POINTS, streamlines=SYNTHETIC_STREAMLINES)
    folder = data_dir / "cfd" / geometry_version / mode.value / mesh
    folder.mkdir(parents=True)
    pack(case, folder / "result.tar.gz")
    return folder


SYNTHETIC_STREAMLINES = [
    np.stack(
        [
            np.arange(-1.8, 6.0, 0.05),
            np.full(156, 0.3 * (index - 2)),
            np.full(156, 0.2),
            np.full(156, 66.0),
            np.full(156, 1.0),
            np.full(156, 0.1),
        ],
        axis=1,
    )
    for index in range(5)
]


def wake_velocity(y: float, z: float) -> tuple[float, float, float]:
    return 50.0 + 10.0 * z + 2.0 * y, 0.5 * y, 0.1 * z


NEWLINE = chr(10)
TAB = chr(9)


def write_fields(
    directory: Path,
    *,
    surface: NDArray[np.float64],
    streamlines: list[NDArray[np.float64]],
    shuffle_wake: bool = False,
    omitted_wake_points: int = 0,
    wake_y_shift: float = 0.0,
) -> Path:
    post_processing = directory / "postProcessing"
    for name in ("surface", "streamlines", "wake"):
        (post_processing / name).mkdir(parents=True, exist_ok=True)
    surface_lines = [f"# Cp  FACE_DATA {len(surface)}", "# x y z  Cp"]
    surface_lines += [" ".join(repr(float(value)) for value in row) for row in surface]
    (post_processing / "surface" / "Cp_car.raw").write_text(NEWLINE.join(surface_lines) + NEWLINE)
    track_lines = ["track,x,y,z,U_x,U_y,U_z"]
    for track, points in enumerate(streamlines):
        track_lines += [f"{track}," + ",".join(repr(float(value)) for value in row) for row in points]
    (post_processing / "streamlines" / "streamlines.csv").write_text(NEWLINE.join(track_lines) + NEWLINE)
    grid = [(z, y) for z in WAKE_Z for y in WAKE_Y]
    wake_rows: list[tuple[float, ...]] = []
    for index, (z, y) in enumerate(grid):
        shifted_y = y + (wake_y_shift if index == 3 else 0.0)
        wake_rows.append((WAKE_X, shifted_y, z, *wake_velocity(y, z)))
    if shuffle_wake:
        wake_rows = [wake_rows[index] for index in np.random.default_rng(3).permutation(len(wake_rows))]
    wake_rows = wake_rows[: len(wake_rows) - omitted_wake_points]
    wake_lines = [" ".join(repr(float(value)) + " " + TAB for value in row) for row in wake_rows]
    (post_processing / "wake" / "wakePlane_U.xy").write_text(NEWLINE.join(wake_lines) + NEWLINE)
    return directory
