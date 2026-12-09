from dataclasses import dataclass

import numpy as np
from build123d import Solid
from numpy.typing import NDArray
from OCP.BRepMesh import BRepMesh_IncrementalMesh

LINEAR_DEFLECTION = 1.5
ANGULAR_DEFLECTION = 0.25
FRONTAL_AREA_CELL = 2.0
CELLS_PER_BATCH = 2_000_000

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
    collapsed = (
        (triangles[:, 0] == triangles[:, 1])
        | (triangles[:, 1] == triangles[:, 2])
        | (triangles[:, 2] == triangles[:, 0])
    )
    return TriangleMesh(vertices=vertices, triangles=triangles[~collapsed].astype(np.int64))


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
