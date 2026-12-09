import re
import tarfile
from collections.abc import Iterable
from pathlib import Path

MESH_ARCHIVE = "mesh.tar"
STATE_ARCHIVE = re.compile(r"^state-(\d+)\.tar$")
STATES_KEPT = 2
LOGGED_TIME = re.compile(r"^Time = (\d+)", re.MULTILINE)
ITERATIONS_BEFORE_COMPLETE = 2


def archive_mesh(case: Path, checkpoints: Path) -> None:
    _write_archive(checkpoints / MESH_ARCHIVE, case, sorted(case.iterdir()))


def archive_state(case: Path, checkpoints: Path, time: int, extra: Iterable[Path]) -> None:
    members = [*sorted(case.glob(f"processor*/{time}")), *extra]
    _write_archive(checkpoints / f"state-{time:06d}.tar", case, [member for member in members if member.exists()])
    for _, stale in list_states(checkpoints)[:-STATES_KEPT]:
        stale.unlink()


def list_states(checkpoints: Path) -> list[tuple[int, Path]]:
    matches = ((STATE_ARCHIVE.match(path.name), path) for path in checkpoints.glob("state-*.tar"))
    return sorted((int(match.group(1)), path) for match, path in matches if match)


def restore(case: Path, checkpoints: Path, before: int) -> int:
    _extract(checkpoints / MESH_ARCHIVE, case)
    states = [(time, path) for time, path in list_states(checkpoints) if time < before]
    if not states:
        return 0
    time, latest = states[-1]
    _extract(latest, case)
    return time


def latest_complete_time(case: Path, solver_log: str) -> int | None:
    logged = [int(value) for value in LOGGED_TIME.findall(solver_log)]
    if not logged:
        return None
    limit = logged[-1] - ITERATIONS_BEFORE_COMPLETE
    written = [int(path.name) for path in case.glob("processor0/*") if path.name.isdigit()]
    complete = [time for time in written if 0 < time <= limit]
    return max(complete, default=None)


def _write_archive(target: Path, root: Path, members: Iterable[Path]) -> None:
    target.parent.mkdir(parents=True, exist_ok=True)
    partial = target.with_name(f"{target.name}.part")
    with tarfile.open(partial, "w") as archive:
        for member in members:
            archive.add(member, arcname=member.relative_to(root).as_posix())
    partial.replace(target)


def _extract(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    with tarfile.open(source) as archive:
        archive.extractall(target, filter="data")
