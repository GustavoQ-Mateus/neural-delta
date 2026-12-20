import argparse
import os
import sys
from pathlib import Path

from nd_cloud import shell
from nd_cloud.leftovers import report_leftovers
from nd_cloud.pricing import MESH_CELLS
from nd_cloud.results import fetch, show_status
from nd_cloud.up import Operator, UpOptions, bring_up, tear_down

MODES = ("CORNER_MODE", "STRAIGHT_MODE")
DEFAULT_JOBS = ["CORNER_MODE:standard", "STRAIGHT_MODE:standard"]


def main() -> int:
    parser = _parser()
    arguments = parser.parse_args()
    try:
        if arguments.command == "up":
            return _up(arguments)
        if arguments.command == "status":
            return show_status(shell.aws)
        if arguments.command == "fetch":
            if not arguments.data_dir:
                parser.error("give --data-dir or set ND_DATA_DIR")
            return fetch(shell.aws, Path(arguments.data_dir))
        if arguments.command == "destroy":
            return tear_down(shell.aws, shell.terraform)
        return report_leftovers(shell.aws)
    except shell.CommandError as error:
        print(f"error: {error}", file=sys.stderr)
        return 1


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="nd_cloud", description="Run the CFD of Neural Delta on AWS")
    commands = parser.add_subparsers(dest="command", required=True)
    up = commands.add_parser("up", help="estimate the cost, ask for confirmation and apply")
    up.add_argument("--geometry-dir", type=Path, required=True)
    up.add_argument("--job", action="append", type=_job, help="MODE:mesh, repeatable")
    up.add_argument("--on-demand", action="store_true", help="the reserve of ADR 0011")
    up.add_argument("--zone", help="defaults to the cheapest spot zone")
    up.add_argument("--hours", type=float, help="overrides the estimated duration")
    up.add_argument("--max-hours", type=int, help="spot defaults to 8, on demand to a ceiling computed for the run")
    commands.add_parser("status", help="instance state, objects in the bucket and last log lines")
    download = commands.add_parser("fetch", help="download results and logs, with hash and URL")
    download.add_argument("--data-dir", default=os.environ.get("ND_DATA_DIR"))
    commands.add_parser("destroy", help="check the identity and run terraform destroy, which asks for confirmation")
    commands.add_parser("leftovers", help="fail if anything besides the state bucket and the budget is left")
    return parser


def _job(value: str) -> tuple[str, str]:
    mode, _, mesh = value.partition(":")
    if mode not in MODES or mesh not in MESH_CELLS:
        raise argparse.ArgumentTypeError(f"expected MODE:mesh, with {MODES} and {sorted(MESH_CELLS)}")
    return mode, mesh


def _up(arguments: argparse.Namespace) -> int:
    if shell.capture(["git", "status", "--porcelain", "--", "cfd"], cwd=shell.REPOSITORY).strip():
        print("cfd/ has uncommitted changes. Commit them so that case-meta.json records what really ran.")
        return 1
    options = UpOptions(
        geometry_directory=arguments.geometry_dir,
        jobs=arguments.job or [_job(value) for value in DEFAULT_JOBS],
        git_commit=shell.capture(["git", "rev-parse", "HEAD"], cwd=shell.REPOSITORY).strip(),
        on_demand=arguments.on_demand,
        zone=arguments.zone,
        hours=arguments.hours,
        maximum_hours=arguments.max_hours,
    )
    return bring_up(options, Operator(shell.aws, shell.terraform, input, shell.INFRA_DIRECTORY))


if __name__ == "__main__":
    sys.exit(main())
