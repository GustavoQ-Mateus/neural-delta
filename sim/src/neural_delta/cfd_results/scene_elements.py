from collections.abc import Sequence
from dataclasses import dataclass, replace

import numpy as np
from numpy.typing import NDArray

from neural_delta.aero.force_model import AeroForceModel
from neural_delta.aero.mode import AeroMode
from neural_delta.cfd_results.case_fields import Streamline, SurfacePressure
from neural_delta.geometry.gltf import GltfMesh, fia_to_gltf, gltf_to_fia
from neural_delta.geometry.proximity import nearest_indices

FORCE_CURVE_MAXIMUM_SPEED = 100.0
FORCE_CURVE_SPEED_STEP = 5.0
MAXIMUM_STREAMLINES = 100
STREAMLINE_POINT_SPACING = 0.1
POSITION_DECIMALS = 3
RATIO_DECIMALS = 4
FORCE_DECIMALS = 2
PRESSURE_ATTRIBUTE = "_PRESSURE_COEFFICIENT"


@dataclass(frozen=True, slots=True)
class ForceCurvePoint:
    speed: float
    downforce: float
    drag: float


@dataclass(frozen=True, slots=True)
class SceneStreamline:
    points: tuple[float, ...]
    speed_ratio: tuple[float, ...]


@dataclass(frozen=True, slots=True)
class SampledPressure:
    values: NDArray[np.float64]
    maximum_distance: float


@dataclass(frozen=True, slots=True)
class PressureMeshes:
    meshes: list[GltfMesh]
    minimum: float
    maximum: float
    maximum_distance: float


def force_curve(model: AeroForceModel, mode: AeroMode) -> list[ForceCurvePoint]:
    count = round(FORCE_CURVE_MAXIMUM_SPEED / FORCE_CURVE_SPEED_STEP)
    speeds = [step * FORCE_CURVE_SPEED_STEP for step in range(count + 1)]
    return [
        ForceCurvePoint(
            speed=speed,
            downforce=round(model.downforce(speed, mode), FORCE_DECIMALS) + 0.0,
            drag=round(model.drag(speed, mode), FORCE_DECIMALS) + 0.0,
        )
        for speed in speeds
    ]


def reduce_streamlines(
    streamlines: Sequence[Streamline],
    *,
    reference_speed: float,
    cut_x: float,
) -> list[SceneStreamline]:
    reduced = [
        line for line in (_reduce(streamline, reference_speed, cut_x) for streamline in streamlines) if line is not None
    ]
    if len(reduced) <= MAXIMUM_STREAMLINES:
        return reduced
    chosen = np.unique(np.linspace(0, len(reduced) - 1, MAXIMUM_STREAMLINES).round().astype(np.int64))
    return [reduced[index] for index in chosen]


def pressure_per_vertex(surface: SurfacePressure, vertices: NDArray[np.float64]) -> SampledPressure:
    indices, distances = nearest_indices(surface.points, vertices)
    return SampledPressure(values=surface.coefficient[indices], maximum_distance=float(distances.max(initial=0.0)))


def add_pressure(meshes: Sequence[GltfMesh], surface: SurfacePressure) -> PressureMeshes:
    sampled = [pressure_per_vertex(surface, gltf_to_fia(mesh.positions.astype(np.float64))) for mesh in meshes]
    with_pressure = [
        replace(
            mesh, extra_attributes={**mesh.extra_attributes, PRESSURE_ATTRIBUTE: pressure.values.astype(np.float32)}
        )
        for mesh, pressure in zip(meshes, sampled, strict=True)
    ]
    every_value = np.concatenate([pressure.values for pressure in sampled])
    return PressureMeshes(
        meshes=with_pressure,
        minimum=float(every_value.min()),
        maximum=float(every_value.max()),
        maximum_distance=max(pressure.maximum_distance for pressure in sampled),
    )


def _reduce(streamline: Streamline, reference_speed: float, cut_x: float) -> SceneStreamline | None:
    inside = streamline.points[:, 0] <= cut_x
    points, velocity = streamline.points[inside], streamline.velocity[inside]
    if len(points) < 2:
        return None
    arc_length = np.concatenate([[0.0], np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))])
    wanted = np.arange(0.0, arc_length[-1], STREAMLINE_POINT_SPACING)
    kept = np.unique(np.concatenate([np.searchsorted(arc_length, wanted), [len(points) - 1]]))
    if len(kept) < 2:
        return None
    speed_ratio = np.linalg.norm(velocity[kept], axis=1) / reference_speed
    return SceneStreamline(
        points=tuple(np.round(fia_to_gltf(points[kept]), POSITION_DECIMALS).reshape(-1).tolist()),
        speed_ratio=tuple(np.round(speed_ratio, RATIO_DECIMALS).tolist()),
    )
