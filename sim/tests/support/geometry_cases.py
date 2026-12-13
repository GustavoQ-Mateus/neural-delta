import hashlib
import json
from pathlib import Path

import numpy as np

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry.export import FileDigest, GeometryDescription, ModeFiles, WheelDescription
from neural_delta.geometry.gltf import GltfMesh, fia_to_gltf, write_glb
from neural_delta.geometry.wheels import ROTATION_AXIS, WheelName

REGIONS = ["body", "wheel_front_left", "wheel_front_right", "wheel_rear_left", "wheel_rear_right"]
REFERENCE_AREA = 1.365188
REGULATION_EDITION = "2026-C-Iss21"


def synthetic_meshes(shift: float) -> list[GltfMesh]:
    near_the_first_faces = [[0.05 + shift, 0.0, 0.2], [1.05 + shift, 0.5, 0.3], [2.05 + shift, -0.5, 0.4]]
    near_the_last_face = [[3.05 + shift, 0.0, 0.5]] * 3
    meshes: list[GltfMesh] = []
    for region in REGIONS:
        fia_points = near_the_first_faces if region == "body" else near_the_last_face
        positions = fia_to_gltf(np.array(fia_points, dtype=np.float64)).astype(np.float32)
        meshes.append(
            GltfMesh(
                name=region,
                positions=positions,
                normals=np.tile(np.array([0.0, 1.0, 0.0], dtype=np.float32), (3, 1)),
                indices=np.arange(3, dtype=np.uint32),
            )
        )
    return meshes


def write_geometry_folder(data_dir: Path, version: str, stl_sha256: dict[AeroMode, str]) -> Path:
    directory = data_dir / "geometry" / version
    directory.mkdir(parents=True)
    modes: dict[AeroMode, ModeFiles] = {}
    for index, mode in enumerate(AeroMode):
        content = write_glb(synthetic_meshes(shift=0.01 * index))
        (directory / f"{mode.value}.glb").write_bytes(content)
        modes[mode] = ModeFiles(
            stl=FileDigest(path=f"{mode.value}.stl", sha256=stl_sha256[mode]),
            glb=FileDigest(path=f"{mode.value}.glb", sha256=hashlib.sha256(content).hexdigest()),
        )
    description = GeometryDescription(
        geometry_version=version,
        regulation_edition=REGULATION_EDITION,
        reference_area=REFERENCE_AREA,
        ground_height=-0.04,
        wheels={name: WheelDescription(center=(0.0, 0.8, 0.3), radius=0.35, axis=ROTATION_AXIS) for name in WheelName},
        modes=modes,
    )
    (directory / "geometry.json").write_text(
        json.dumps(description.model_dump(mode="json"), indent=2, sort_keys=True) + chr(10), encoding="utf-8"
    )
    return directory
