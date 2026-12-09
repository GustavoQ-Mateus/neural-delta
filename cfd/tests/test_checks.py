import pytest

from nd_cfd.checks import CheckError, require_complete_refinement, require_valid_mesh, require_valid_surface

GOOD_SURFACE = """Surface has no illegal triangles.
Surface is closed. All edges connected to two faces.
Surface is not self-intersecting
"""
GOOD_MESH = """Mesh stats
    cells:            122983
Mesh OK.
"""


def test_closed_surface_without_self_intersection_passes() -> None:
    require_valid_surface(GOOD_SURFACE)


@pytest.mark.parametrize(
    ("missing", "problem"),
    [("is closed", "not closed"), ("not self-intersecting", "intersects itself"), ("no illegal", "illegal")],
)
def test_surface_without_an_approval_sentence_fails(missing: str, problem: str) -> None:
    log = "\n".join(line for line in GOOD_SURFACE.splitlines() if missing not in line)

    with pytest.raises(CheckError, match=problem):
        require_valid_surface(log)


def test_approved_mesh_reports_its_cell_count() -> None:
    assert require_valid_mesh(GOOD_MESH) == 122983


def test_mesh_with_failed_checks_fails() -> None:
    log = "    cells:            10\n ***Max skewness = 8\n\nFailed 1 mesh checks.\n"

    with pytest.raises(CheckError, match="Failed 1 mesh checks"):
        require_valid_mesh(log)


def test_refinement_that_hit_the_cell_limit_fails() -> None:
    log = (
        "Stopping refining since too few cells selected.\nNo cells marked for refinement since reached limit 120000.\n"
    )

    with pytest.raises(CheckError, match="reached limit 120000"):
        require_complete_refinement(log)


def test_refinement_that_ended_by_itself_passes() -> None:
    require_complete_refinement("Stopping refining since too few cells selected.\n")
