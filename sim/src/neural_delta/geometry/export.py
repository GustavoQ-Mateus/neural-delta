import hashlib
import json
from pathlib import Path

import numpy as np
from pydantic import BaseModel, ConfigDict

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry import design
from neural_delta.geometry.car import build_car
from neural_delta.geometry.gltf import GltfMesh, fia_to_gltf, write_glb
from neural_delta.geometry.mesh import (
    TriangleMesh,
    frontal_area,
    merge_close_vertices,
    open_or_shared_edges,
    tessellate,
    vertex_normals,
    weld,
)
from neural_delta.geometry.wheels import ROTATION_AXIS, WheelName, wheel_center, wheel_dimensions
from neural_delta.platform.regulation import REGULATION_EDITION

GEOMETRY_DIRECTORY = "geometry"
GEOMETRY_FILE_NAME = "geometry.json"
MILLIMETERS_PER_METER = 1000.0
METER_DECIMALS = 6
CLOSE_VERTEX_DISTANCE = 1e-5
REFERENCE_AREA_MODE = AeroMode.CORNER_MODE


class FileDigest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    path: str
    sha256: str


class ModeFiles(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    stl: FileDigest
    glb: FileDigest


class WheelDescription(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    center: tuple[float, float, float]
    radius: float
    axis: tuple[float, float, float]


class GeometryDescription(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    geometry_version: str
    regulation_edition: str
    reference_area: float
    ground_height: float
    wheels: dict[WheelName, WheelDescription]
    modes: dict[AeroMode, ModeFiles]


class OpenSurfaceError(Exception):
    def __init__(self, region: str, edges: int) -> None:
        super().__init__(f"surface of {region} is not closed: {edges} edges are not shared by two triangles")


def build_geometry(data_dir: Path) -> Path:
    directory = data_dir / GEOMETRY_DIRECTORY / design.GEOMETRY_VERSION
    directory.mkdir(parents=True, exist_ok=True)
    modes: dict[AeroMode, ModeFiles] = {}
    reference_area = 0.0
    for mode in AeroMode:
        car = build_car(mode)
        surfaces = {region: tessellate(solid) for region, solid in car.regions().items()}
        modes[mode] = ModeFiles(
            stl=_write(directory / f"{mode.value}.stl", stl_bytes(surfaces)),
            glb=_write(directory / f"{mode.value}.glb", glb_bytes(surfaces)),
        )
        if mode is REFERENCE_AREA_MODE:
            reference_area = _reference_area(list(surfaces.values()))
    description = GeometryDescription(
        geometry_version=design.GEOMETRY_VERSION,
        regulation_edition=REGULATION_EDITION,
        reference_area=reference_area,
        ground_height=design.GROUND_HEIGHT / MILLIMETERS_PER_METER,
        wheels={name: _describe_wheel(name) for name in WheelName},
        modes=modes,
    )
    document = json.dumps(description.model_dump(mode="json"), indent=2, sort_keys=True) + "\n"
    (directory / GEOMETRY_FILE_NAME).write_bytes(document.encode("utf-8"))
    return directory


def load_geometry(directory: Path) -> GeometryDescription:
    return GeometryDescription.model_validate_json((directory / GEOMETRY_FILE_NAME).read_bytes())


def welded_in_meters(surface: TriangleMesh) -> TriangleMesh:
    scaled = TriangleMesh(surface.vertices / MILLIMETERS_PER_METER, surface.triangles)
    return weld(merge_close_vertices(scaled, CLOSE_VERTEX_DISTANCE), METER_DECIMALS)


def stl_bytes(surfaces: dict[str, TriangleMesh]) -> bytes:
    lines: list[str] = []
    for region, surface in surfaces.items():
        welded = welded_in_meters(surface)
        open_edges = open_or_shared_edges(welded)
        if open_edges:
            raise OpenSurfaceError(region, open_edges)
        corners = welded.corners()
        normals = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
        lengths = np.linalg.norm(normals, axis=1, keepdims=True)
        normals = np.divide(normals, lengths, out=np.zeros_like(normals), where=lengths > 0) + 0.0
        lines.append(f"solid {region}")
        for normal, triangle in zip(normals.tolist(), corners.tolist(), strict=True):
            lines.append("facet normal {:.6f} {:.6f} {:.6f}".format(*normal))
            lines.append("outer loop")
            lines.extend("vertex {:.6f} {:.6f} {:.6f}".format(*vertex) for vertex in triangle)
            lines.append("endloop")
            lines.append("endfacet")
        lines.append(f"endsolid {region}")
    return ("\n".join(lines) + "\n").encode("ascii")


def glb_bytes(surfaces: dict[str, TriangleMesh]) -> bytes:
    meshes = [
        GltfMesh(
            name=region,
            positions=fia_to_gltf(surface.vertices / MILLIMETERS_PER_METER).astype(np.float32),
            normals=fia_to_gltf(vertex_normals(surface)).astype(np.float32),
            indices=surface.triangles.reshape(-1).astype(np.uint32),
        )
        for region, surface in surfaces.items()
    ]
    return write_glb(meshes)


def _reference_area(surfaces: list[TriangleMesh]) -> float:
    area = frontal_area(surfaces, design.GROUND_HEIGHT)
    return round(area / MILLIMETERS_PER_METER**2, METER_DECIMALS)


def _describe_wheel(name: WheelName) -> WheelDescription:
    center_x, center_y, center_z = (value / MILLIMETERS_PER_METER for value in wheel_center(name))
    return WheelDescription(
        center=(center_x, center_y, center_z),
        radius=wheel_dimensions(name).tyre_radius / MILLIMETERS_PER_METER,
        axis=ROTATION_AXIS,
    )


def _write(path: Path, content: bytes) -> FileDigest:
    path.write_bytes(content)
    return FileDigest(path=path.name, sha256=hashlib.sha256(content).hexdigest())
