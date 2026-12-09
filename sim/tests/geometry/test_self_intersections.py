from collections.abc import Sequence

import numpy as np
import pytest

from neural_delta.geometry.mesh import TriangleMesh, self_intersections

FLAT_TRIANGLE = [(0.0, 0.0, 0.0), (10.0, 0.0, 0.0), (0.0, 10.0, 0.0)]


def mesh_of(*triangles: Sequence[tuple[float, float, float]]) -> TriangleMesh:
    vertices = np.array([vertex for triangle in triangles for vertex in triangle], dtype=np.float64)
    return TriangleMesh(vertices=vertices, triangles=np.arange(len(vertices)).reshape(-1, 3))


def test_a_triangle_crossing_another_is_reported_where_they_cross() -> None:
    crossing = [(2.0, 2.0, -1.0), (2.0, 2.0, 1.0), (20.0, 20.0, 0.0)]

    points = self_intersections(mesh_of(FLAT_TRIANGLE, crossing))

    assert any(np.allclose(point, (2.0, 2.0, 0.0)) for point in points)


def test_separate_triangles_have_no_self_intersection() -> None:
    above = [(0.0, 0.0, 1.0), (10.0, 0.0, 1.0), (0.0, 10.0, 1.0)]

    points = self_intersections(mesh_of(FLAT_TRIANGLE, above))

    assert len(points) == 0


def test_triangles_sharing_an_edge_have_no_self_intersection() -> None:
    mesh = TriangleMesh(
        vertices=np.array([(0, 0, 0), (10, 0, 0), (0, 10, 0), (10, 10, 3)], dtype=np.float64),
        triangles=np.array([(0, 1, 2), (1, 3, 2)]),
    )

    points = self_intersections(mesh)

    assert len(points) == 0


@pytest.mark.parametrize("offset", [0.0, 500.0, -500.0])
def test_a_crossing_is_found_far_from_the_origin_among_many_triangles(offset: float) -> None:
    grid = [
        [(offset + x, y, 0.0), (offset + x + 1, y, 0.0), (offset + x, y + 1, 0.0)]
        for x in range(0, 120, 2)
        for y in range(0, 120, 2)
    ]
    needle = [(offset + 60.2, 60.2, -1.0), (offset + 60.2, 60.2, 1.0), (offset + 60.3, 90.0, 5.0)]

    points = self_intersections(mesh_of(*grid, needle))

    assert any(np.allclose(point, (offset + 60.2, 60.2, 0.0)) for point in points)
