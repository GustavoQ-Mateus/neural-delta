import argparse
import sys
from pathlib import Path

from nd_cfd import settings
from nd_cfd.checks import CheckError
from nd_cfd.foam import FoamError
from nd_cfd.geometry import GeometryError, load_geometry
from nd_cfd.parameters import Job
from nd_cfd.run import ResumeError, execute

MODES = ("CORNER_MODE", "STRAIGHT_MODE")
MINIMUM_CORES = 2


def main() -> int:
    parser = argparse.ArgumentParser(prog="nd_cfd", description="Run one mode of the car on one mesh")
    parser.add_argument("--geometry", type=Path, required=True, help="path to geometry.json")
    parser.add_argument("--mode", choices=MODES, required=True)
    parser.add_argument("--mesh", choices=sorted(settings.MESH_LEVELS), required=True)
    parser.add_argument("--work", type=Path, required=True, help="folder for case, checkpoint and result")
    parser.add_argument("--cores", type=int, required=True)
    parser.add_argument("--iterations", type=int, help="defaults to the value of the mesh level")
    parser.add_argument("--checkpoint-seconds", type=int, default=settings.DEFAULT_CHECKPOINT_SECONDS)
    parser.add_argument(
        "--case-configuration",
        default="",
        help="key of the case configuration, a result or checkpoint of another key is ignored",
    )
    arguments = parser.parse_args()
    if arguments.cores < MINIMUM_CORES:
        parser.error(f"--cores must be at least {MINIMUM_CORES}")
    mesh = settings.MESH_LEVELS[arguments.mesh]
    job = Job(
        mode=arguments.mode,
        mesh=mesh,
        cores=arguments.cores,
        iterations=arguments.iterations or mesh.iterations,
        checkpoint_seconds=arguments.checkpoint_seconds,
        case_configuration=arguments.case_configuration,
    )
    try:
        result = execute(load_geometry(arguments.geometry, job.mode), job, arguments.work)
    except (CheckError, FoamError, GeometryError, ResumeError) as error:
        print(f"error: {error}", file=sys.stderr, flush=True)
        return 1
    print(f"result written to {result}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
