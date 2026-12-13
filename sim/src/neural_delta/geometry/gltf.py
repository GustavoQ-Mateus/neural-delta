from collections.abc import Mapping
from dataclasses import dataclass, field

import numpy as np
from numpy.typing import NDArray
from pygltflib import (  # pyright: ignore[reportMissingTypeStubs]
    ARRAY_BUFFER,
    ELEMENT_ARRAY_BUFFER,
    FLOAT,
    GLTF2,
    SCALAR,
    UNSIGNED_INT,
    VEC3,
    Accessor,
    Asset,
    Attributes,
    Buffer,
    BufferView,
    Mesh,
    Node,
    Primitive,
    Scene,
)

GENERATOR_NAME = "neural-delta"
POSITION_ATTRIBUTE = "POSITION"
NORMAL_ATTRIBUTE = "NORMAL"


@dataclass(frozen=True, slots=True)
class GltfMesh:
    name: str
    positions: NDArray[np.float32]
    normals: NDArray[np.float32]
    indices: NDArray[np.uint32]
    extra_attributes: Mapping[str, NDArray[np.float32]] = field(default_factory=dict[str, NDArray[np.float32]])


class InvalidGlbError(Exception):
    pass


def fia_to_gltf(points: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.stack([-points[..., 1], points[..., 2], -points[..., 0]], axis=-1) + 0.0


def gltf_to_fia(points: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.stack([-points[..., 2], -points[..., 0], points[..., 1]], axis=-1) + 0.0


def write_glb(meshes: list[GltfMesh]) -> bytes:
    writer = _BufferWriter()
    gltf_meshes: list[Mesh] = []
    for mesh in meshes:
        attributes = Attributes(
            POSITION=writer.add_vectors(mesh.positions, with_bounds=True),
            NORMAL=writer.add_vectors(mesh.normals, with_bounds=False),
        )
        for name, values in mesh.extra_attributes.items():
            setattr(attributes, name, writer.add_scalars(values))
        primitive = Primitive(attributes=attributes, indices=writer.add_indices(mesh.indices))
        gltf_meshes.append(Mesh(name=mesh.name, primitives=[primitive]))
    gltf = GLTF2(
        asset=Asset(version="2.0", generator=GENERATOR_NAME),
        scene=0,
        scenes=[Scene(nodes=list(range(len(meshes))))],
        nodes=[Node(name=mesh.name, mesh=index) for index, mesh in enumerate(meshes)],
        meshes=gltf_meshes,
        accessors=writer.accessors,
        bufferViews=writer.views,
        buffers=[Buffer(byteLength=len(writer.blob))],
    )
    gltf.set_binary_blob(bytes(writer.blob))  # pyright: ignore[reportUnknownMemberType]
    return b"".join(gltf.save_to_bytes())  # pyright: ignore[reportUnknownArgumentType]


def read_glb(content: bytes) -> list[GltfMesh]:
    gltf = GLTF2.load_from_bytes(content)  # pyright: ignore[reportUnknownMemberType]
    if gltf is None:
        raise InvalidGlbError("content is not a binary glTF")
    blob = gltf.binary_blob()
    if blob is None:
        raise InvalidGlbError("content has no binary chunk")

    def values(accessor_index: int | None) -> NDArray[np.float64]:
        if accessor_index is None:
            raise InvalidGlbError("mesh is missing a required accessor")
        accessor = gltf.accessors[accessor_index]
        view = gltf.bufferViews[accessor.bufferView or 0]
        kind = "<u4" if accessor.componentType == UNSIGNED_INT else "<f4"
        width = 3 if accessor.type == VEC3 else 1
        offset = int(view.byteOffset or 0)
        data = np.frombuffer(blob, dtype=kind, count=accessor.count * width, offset=offset)
        return data.astype(np.float64).reshape(-1, 3) if width == 3 else data.astype(np.float64)

    meshes: list[GltfMesh] = []
    for mesh in gltf.meshes:
        primitive = mesh.primitives[0]
        attributes: dict[str, int | None] = vars(primitive.attributes)
        meshes.append(
            GltfMesh(
                name=mesh.name or "",
                positions=values(attributes[POSITION_ATTRIBUTE]).astype(np.float32),
                normals=values(attributes[NORMAL_ATTRIBUTE]).astype(np.float32),
                indices=values(primitive.indices).astype(np.uint32),
                extra_attributes={
                    name: values(index).astype(np.float32)
                    for name, index in attributes.items()
                    if name.startswith("_") and index is not None
                },
            )
        )
    return meshes


class _BufferWriter:
    def __init__(self) -> None:
        self.blob = bytearray()
        self.accessors: list[Accessor] = []
        self.views: list[BufferView] = []

    def add_vectors(self, vectors: NDArray[np.float32], *, with_bounds: bool) -> int:
        accessor = Accessor(componentType=FLOAT, count=len(vectors), type=VEC3)
        if with_bounds:
            accessor.min = [float(value) for value in vectors.min(axis=0)]
            accessor.max = [float(value) for value in vectors.max(axis=0)]
        return self._add(vectors.astype(np.float32).tobytes(), accessor, ARRAY_BUFFER)

    def add_scalars(self, values: NDArray[np.float32]) -> int:
        accessor = Accessor(componentType=FLOAT, count=len(values), type=SCALAR)
        return self._add(values.astype(np.float32).tobytes(), accessor, ARRAY_BUFFER)

    def add_indices(self, indices: NDArray[np.uint32]) -> int:
        accessor = Accessor(componentType=UNSIGNED_INT, count=indices.size, type=SCALAR)
        return self._add(indices.astype(np.uint32).tobytes(), accessor, ELEMENT_ARRAY_BUFFER)

    def _add(self, data: bytes, accessor: Accessor, target: int) -> int:
        accessor.bufferView = len(self.views)
        self.views.append(BufferView(buffer=0, byteOffset=len(self.blob), byteLength=len(data), target=target))
        self.accessors.append(accessor)
        self.blob.extend(data)
        return len(self.accessors) - 1
