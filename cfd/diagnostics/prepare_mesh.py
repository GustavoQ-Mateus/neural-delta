import sys
from pathlib import Path

from nd_cfd import run, settings
from nd_cfd.geometry import load_geometry
from nd_cfd.parameters import Job

CORES = 6
ITERATIONS = 2000
CHECKPOINT_SECONDS = 600
MEDIUM_MESH = settings.MeshLevel("medium", 0.8, (5, 6), 6, 4, 3, 2, 3, ITERATIONS, 21, 8)


def main(mode: str, mesh: str, geometry_file: Path, work: Path) -> None:
    settings.MESH_LEVELS[MEDIUM_MESH.name] = MEDIUM_MESH
    job = Job(mode, settings.MESH_LEVELS[mesh], CORES, ITERATIONS, CHECKPOINT_SECONDS)
    geometry = load_geometry(geometry_file, mode)
    base = work / f"base_{mode}_{mesh}"
    state = run._prepare(geometry, job, base / "case", base / "checkpoint")  # pyright: ignore[reportPrivateUsage]
    print("cells", state.mesh_cell_count)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4]))
