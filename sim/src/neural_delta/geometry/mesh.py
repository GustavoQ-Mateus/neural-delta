from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
from build123d import Solid
from numpy.typing import NDArray
from OCP.BRepMesh import BRepMesh_IncrementalMesh

from neural_delta.geometry.proximity import clusters_of, pairs_within

LINEAR_DEFLECTION = 1.5
ANGULAR_DEFLECTION = 0.25
FRONTAL_AREA_CELL = 2.0
CELLS_PER_BATCH = 2_000_000
PAIRS_PER_BLOCK = 40_000
MAXIMUM_SPLIT_DEPTH = 40
INTERSECTION_TOLERANCE = 1e-9

Vertices = NDArray[np.float64]
Triangles = NDArray[np.int64]


@dataclass(frozen=True, slots=True)
class TriangleMesh:
    vertices: Vertices
    triangles: Triangles

    def corners(self) -> NDArray[np.float64]:
        return self.vertices[self.triangles]


def tessellate(solid: Solid) -> TriangleMesh:
    BRepMesh_IncrementalMesh(solid.wrapped, LINEAR_DEFLECTION, False, ANGULAR_DEFLECTION, False)
    vertices, triangles = solid.tessellate(LINEAR_DEFLECTION, ANGULAR_DEFLECTION)
    return TriangleMesh(
        vertices=np.array([(vertex.X, vertex.Y, vertex.Z) for vertex in vertices], dtype=np.float64),
        triangles=np.array(triangles, dtype=np.int64),
    )


def weld(mesh: TriangleMesh, decimals: int) -> TriangleMesh:
    rounded = np.round(mesh.vertices, decimals) + 0.0
    vertices, inverse = np.unique(rounded, axis=0, return_inverse=True)
    triangles = inverse.reshape(-1)[mesh.triangles]
    return TriangleMesh(vertices=vertices, triangles=triangles[~_collapsed(triangles)].astype(np.int64))


def merge_close_vertices(mesh: TriangleMesh, distance: float) -> TriangleMesh:
    count = len(mesh.vertices)
    cluster = clusters_of(count, pairs_within(mesh.vertices, distance))
    first_in_cluster = np.full(int(cluster.max(initial=-1)) + 1, count, dtype=np.int64)
    np.minimum.at(first_in_cluster, cluster, np.arange(count))
    triangles = first_in_cluster[cluster][mesh.triangles]
    triangles = triangles[~_collapsed(triangles)]
    used, compact = np.unique(triangles, return_inverse=True)
    return TriangleMesh(vertices=mesh.vertices[used], triangles=compact.reshape(-1, 3).astype(np.int64))


def _collapsed(triangles: Triangles) -> NDArray[np.bool_]:
    return (
        (triangles[:, 0] == triangles[:, 1])
        | (triangles[:, 1] == triangles[:, 2])
        | (triangles[:, 2] == triangles[:, 0])
    )


def open_or_shared_edges(mesh: TriangleMesh) -> int:
    edges = np.sort(mesh.triangles[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return int(np.count_nonzero(counts != 2))


def vertex_normals(mesh: TriangleMesh) -> Vertices:
    corners = mesh.corners()
    face_normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    normals = np.zeros_like(mesh.vertices)
    for corner in range(3):
        np.add.at(normals, mesh.triangles[:, corner], face_normals)
    lengths = np.linalg.norm(normals, axis=1, keepdims=True)
    unit = np.divide(normals, lengths, out=np.zeros_like(normals), where=lengths > 0)
    unit[lengths[:, 0] == 0] = (0.0, 0.0, 1.0)
    return unit


def self_intersections(mesh: TriangleMesh) -> Vertices:
    edges = np.unique(np.sort(mesh.triangles[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), axis=1), axis=0)
    segments = mesh.vertices[edges]
    corners = mesh.corners()
    segment_bounds = (segments.min(axis=1), segments.max(axis=1))
    triangle_bounds = (corners.min(axis=1), corners.max(axis=1))
    found: list[Vertices] = []
    for segment_ids, triangle_ids in _overlapping_boxes(segment_bounds, triangle_bounds):
        shares_a_vertex = (edges[segment_ids, :, None] == mesh.triangles[triangle_ids, None, :]).any(axis=(1, 2))
        separate = ~shares_a_vertex
        found.append(_crossing_points(segments[segment_ids[separate]], corners[triangle_ids[separate]]))
    if not found:
        return np.empty((0, 3), dtype=np.float64)
    return np.concatenate(found)


def _overlapping_boxes(
    first: tuple[Vertices, Vertices],
    second: tuple[Vertices, Vertices],
) -> Iterator[tuple[Triangles, Triangles]]:
    pending = [(np.arange(len(first[0])), np.arange(len(second[0])), 0)]
    while pending:
        first_ids, second_ids, depth = pending.pop()
        if len(first_ids) == 0 or len(second_ids) == 0:
            continue
        halves = _split(first, second, first_ids, second_ids)
        small = len(first_ids) * len(second_ids) <= PAIRS_PER_BLOCK
        if small or halves is None or depth >= MAXIMUM_SPLIT_DEPTH:
            overlap = np.ones((len(first_ids), len(second_ids)), dtype=bool)
            for axis in range(3):
                overlap &= first[0][first_ids, axis, None] <= second[1][None, second_ids, axis]
                overlap &= first[1][first_ids, axis, None] >= second[0][None, second_ids, axis]
            rows, columns = np.nonzero(overlap)
            yield first_ids[rows], second_ids[columns]
            continue
        pending.extend((left, right, depth + 1) for left, right in halves)


def _split(
    first: tuple[Vertices, Vertices],
    second: tuple[Vertices, Vertices],
    first_ids: Triangles,
    second_ids: Triangles,
) -> list[tuple[Triangles, Triangles]] | None:
    centers = (first[0][first_ids] + first[1][first_ids]) / 2
    axis = int(np.argmax(np.ptp(centers, axis=0)))
    middle = float(np.median(centers[:, axis]))
    halves: list[tuple[Triangles, Triangles]] = []
    for chosen in (centers[:, axis] <= middle, centers[:, axis] > middle):
        left = first_ids[chosen]
        if len(left) == len(first_ids):
            return None
        if len(left) == 0:
            continue
        reaching = (second[0][second_ids, axis] <= first[1][left, axis].max()) & (
            second[1][second_ids, axis] >= first[0][left, axis].min()
        )
        halves.append((left, second_ids[reaching]))
    return halves


def _crossing_points(segments: Vertices, triangles: Vertices) -> Vertices:
    origin = segments[:, 0]
    direction = segments[:, 1] - origin
    first_side = triangles[:, 1] - triangles[:, 0]
    second_side = triangles[:, 2] - triangles[:, 0]
    normal_part = np.cross(direction, second_side)
    determinant = np.einsum("ij,ij->i", first_side, normal_part)
    scale = np.linalg.norm(direction, axis=1) * np.linalg.norm(first_side, axis=1) * np.linalg.norm(second_side, axis=1)
    crossing = np.abs(determinant) > INTERSECTION_TOLERANCE * scale
    inverse = np.divide(1.0, determinant, out=np.zeros_like(determinant), where=crossing)
    offset = origin - triangles[:, 0]
    first_weight = np.einsum("ij,ij->i", offset, normal_part) * inverse
    cross_offset = np.cross(offset, first_side)
    second_weight = np.einsum("ij,ij->i", direction, cross_offset) * inverse
    along = np.einsum("ij,ij->i", second_side, cross_offset) * inverse
    lowest, highest = -INTERSECTION_TOLERANCE, 1 + INTERSECTION_TOLERANCE
    crossing &= (first_weight >= lowest) & (second_weight >= lowest) & (first_weight + second_weight <= highest)
    crossing &= (along >= lowest) & (along <= highest)
    return origin[crossing] + direction[crossing] * along[crossing, None]


def frontal_area(meshes: list[TriangleMesh], ground_height: float) -> float:
    triangles = np.concatenate([mesh.corners()[:, :, 1:] for mesh in meshes])
    lowest = triangles.reshape(-1, 2).min(axis=0)
    lowest[1] = ground_height
    highest = triangles.reshape(-1, 2).max(axis=0)
    columns, rows = (np.ceil((highest - lowest) / FRONTAL_AREA_CELL).astype(int) + 1).tolist()
    covered = np.zeros((rows, columns), dtype=bool)
    cells = (triangles - lowest) / FRONTAL_AREA_CELL - 0.5
    extents = np.floor(cells.max(axis=1)) - np.ceil(cells.min(axis=1)) + 1
    sizes = 2 ** np.ceil(np.log2(np.maximum(extents.max(axis=1), 1))).astype(int)
    for size in np.unique(sizes).tolist():
        group = cells[sizes == size]
        batch = max(1, CELLS_PER_BATCH // size**2)
        for start in range(0, len(group), batch):
            _cover(covered, group[start : start + batch], size)
    return float(np.count_nonzero(covered)) * FRONTAL_AREA_CELL**2


def _cover(covered: NDArray[np.bool_], triangles: NDArray[np.float64], size: int) -> None:
    rows, columns = covered.shape
    first = np.ceil(triangles.min(axis=1)).astype(int)
    offsets = np.arange(size)
    column = first[:, 0, None, None] + offsets[None, None, :]
    row = first[:, 1, None, None] + offsets[None, :, None]
    column, row = np.broadcast_arrays(column, row)
    a, b, c = (triangles[:, corner, None, None, :] for corner in range(3))
    area = (b[..., 0] - a[..., 0]) * (c[..., 1] - a[..., 1]) - (b[..., 1] - a[..., 1]) * (c[..., 0] - a[..., 0])
    inside = (area != 0) & (column >= 0) & (column < columns) & (row >= 0) & (row < rows)
    for start, end in ((a, b), (b, c), (c, a)):
        side = (end[..., 0] - start[..., 0]) * (row - start[..., 1]) - (end[..., 1] - start[..., 1]) * (
            column - start[..., 0]
        )
        inside &= side * np.sign(area) >= 0
    covered[row[inside], column[inside]] = True
