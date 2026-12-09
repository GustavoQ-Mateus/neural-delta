import numpy as np

from neural_delta.geometry.mesh import TriangleMesh, merge_close_vertices

DISTANCE = 1e-5


def mesh_of(vertices: list[tuple[float, float, float]], triangles: list[tuple[int, int, int]]) -> TriangleMesh:
    return TriangleMesh(vertices=np.array(vertices, dtype=np.float64), triangles=np.array(triangles, dtype=np.int64))


def test_two_close_vertices_become_the_first_one_and_the_triangle_between_them_is_dropped() -> None:
    mesh = mesh_of(
        [(0.0, 0.0, 0.0), (4e-6, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)],
        [(0, 1, 2), (1, 3, 2)],
    )

    merged = merge_close_vertices(mesh, DISTANCE)

    assert len(merged.vertices) == 3
    assert merged.vertices[merged.triangles].tolist() == [[[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0]]]


def test_a_chain_of_close_vertices_collapses_to_one_vertex_and_may_leave_repeated_triangles() -> None:
    mesh = mesh_of(
        [(0.0, 0.0, 0.0), (6e-6, 0.0, 0.0), (12e-6, 0.0, 0.0), (0.0, 1.0, 0.0), (1.0, 0.0, 0.0)],
        [(0, 3, 4), (1, 3, 4), (2, 3, 4)],
    )

    merged = merge_close_vertices(mesh, DISTANCE)

    assert len(merged.vertices) == 3
    assert {tuple(triangle) for triangle in merged.triangles.tolist()} == {(0, 1, 2)}


def test_vertices_farther_apart_than_the_distance_are_left_where_they_are() -> None:
    mesh = mesh_of(
        [(0.0, 0.0, 0.0), (2e-5, 0.0, 0.0), (0.0, 1.0, 0.0)],
        [(0, 1, 2)],
    )

    merged = merge_close_vertices(mesh, DISTANCE)

    assert merged.vertices.tolist() == mesh.vertices.tolist()
    assert merged.triangles.tolist() == [[0, 1, 2]]


def test_vertices_that_no_triangle_uses_after_the_merge_are_removed() -> None:
    mesh = mesh_of(
        [(0.0, 0.0, 0.0), (4e-6, 0.0, 0.0), (0.0, 1.0, 0.0)],
        [(0, 1, 2)],
    )

    merged = merge_close_vertices(mesh, DISTANCE)

    assert len(merged.triangles) == 0
    assert len(merged.vertices) == 0
