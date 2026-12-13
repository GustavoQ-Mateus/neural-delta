import re

SURFACE_REQUIREMENTS = {
    "Surface has no illegal triangles.": "the STL has illegal triangles",
    "Surface is closed. All edges connected to two faces.": "the STL is not closed",
    "Surface is not self-intersecting": "the STL intersects itself",
}
MESH_APPROVED = "Mesh OK."
CELL_COUNT = re.compile(r"^\s*cells:\s+(\d+)\s*$", re.MULTILINE)
FAILED_CHECKS = re.compile(r"^.*Failed \d+ mesh checks\..*$", re.MULTILINE)
CELL_LIMIT_REACHED = re.compile(r"^.*No cells marked for refinement since reached limit \d+\..*$", re.MULTILINE)


class CheckError(Exception):
    pass


def require_valid_surface(log: str) -> None:
    problems = [problem for sentence, problem in SURFACE_REQUIREMENTS.items() if sentence not in log]
    if problems:
        raise CheckError(f"surfaceCheck failed: {', '.join(problems)}")


def require_complete_refinement(log: str) -> None:
    truncated = CELL_LIMIT_REACHED.search(log)
    if truncated:
        raise CheckError(f"snappyHexMesh stopped refining at the cell limit: {truncated.group(0).strip()}")


def require_valid_mesh(log: str) -> int:
    failure = FAILED_CHECKS.search(log)
    if failure or MESH_APPROVED not in log:
        reason = failure.group(0).strip() if failure else f"'{MESH_APPROVED}' not found"
        raise CheckError(f"checkMesh failed: {reason}")
    cells = CELL_COUNT.search(log)
    if not cells:
        raise CheckError("checkMesh did not report the number of cells")
    return int(cells.group(1))
