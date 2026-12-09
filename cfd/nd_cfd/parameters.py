import math
from collections.abc import Iterable
from dataclasses import dataclass

from nd_cfd import settings
from nd_cfd.geometry import Geometry, GeometryError, Vector, Wheel
from nd_cfd.settings import BoxMargins, MeshLevel

CONTACT_TOLERANCE = 1e-6

Box = tuple[Vector, Vector]


@dataclass(frozen=True, slots=True)
class Job:
    mode: str
    mesh: MeshLevel
    cores: int
    iterations: int
    checkpoint_seconds: int
    case_configuration: str = ""


@dataclass(frozen=True, slots=True)
class WakeGrid:
    x: float
    y_range: tuple[float, float]
    z_range: tuple[float, float]
    columns: int
    rows: int


def wheel_omega(wheel: Wheel, ground_height: float) -> float:
    lateral = wheel.axis[1]
    if lateral == 0.0:
        raise GeometryError("a wheel axis needs a lateral component")
    axle_height = wheel.center[2] - ground_height
    if not 0.0 < axle_height <= wheel.radius + CONTACT_TOLERANCE:
        raise GeometryError(
            f"the wheel does not touch the ground: axle {axle_height:.4f} m above it, radius {wheel.radius:.4f} m"
        )
    return math.copysign(settings.REFERENCE_SPEED / axle_height, -lateral)


def reference_length(geometry: Geometry) -> float:
    return geometry.wheels["wheel_rear_left"].center[0] - geometry.wheels["wheel_front_left"].center[0]


def centre_of_rotation(geometry: Geometry) -> Vector:
    front = geometry.wheels["wheel_front_left"].center[0]
    return (front + reference_length(geometry) / 2.0, 0.0, geometry.ground_height)


def domain(geometry: Geometry) -> Box:
    surface = geometry.surface
    ground = geometry.ground_height
    return (
        (surface.minimum[0] - settings.DOMAIN_UPSTREAM, -settings.DOMAIN_HALF_WIDTH, ground),
        (surface.maximum[0] + settings.DOMAIN_DOWNSTREAM, settings.DOMAIN_HALF_WIDTH, ground + settings.DOMAIN_HEIGHT),
    )


def wake_grid(geometry: Geometry) -> WakeGrid:
    ground = geometry.ground_height
    return WakeGrid(
        x=geometry.surface.maximum[0] + settings.WAKE_DOWNSTREAM_OFFSET,
        y_range=(-settings.WAKE_HALF_WIDTH, settings.WAKE_HALF_WIDTH),
        z_range=(ground + settings.WAKE_GROUND_CLEARANCE, ground + settings.WAKE_HEIGHT),
        columns=settings.WAKE_COLUMNS,
        rows=settings.WAKE_ROWS,
    )


def wake_points(grid: WakeGrid) -> list[Vector]:
    return [
        (grid.x, y, z)
        for z in _linear_space(*grid.z_range, grid.rows)
        for y in _linear_space(*grid.y_range, grid.columns)
    ]


def streamline_seeds(geometry: Geometry, mesh: MeshLevel) -> list[Vector]:
    surface = geometry.surface
    x = surface.minimum[0] - settings.STREAMLINE_UPSTREAM_OFFSET
    lowest = geometry.ground_height + settings.STREAMLINE_GROUND_CLEARANCE
    highest = surface.maximum[2] + settings.STREAMLINE_TOP_MARGIN
    return [
        (x, y, z)
        for z in _linear_space(lowest, highest, mesh.streamline_rows)
        for y in _linear_space(surface.minimum[1], surface.maximum[1], mesh.streamline_columns)
    ]


def render_case_parameters(geometry: Geometry, job: Job) -> str:
    mesh = job.mesh
    minimum, maximum = domain(geometry)
    turbulent_energy = 1.5 * (settings.REFERENCE_SPEED * settings.TURBULENCE_INTENSITY) ** 2
    entries: dict[str, str] = {
        "flowVelocity": _vector((settings.REFERENCE_SPEED, 0.0, 0.0)),
        "referenceSpeed": _number(settings.REFERENCE_SPEED),
        "airDensity": _number(settings.AIR_DENSITY),
        "kinematicViscosity": _number(settings.KINEMATIC_VISCOSITY),
        "turbulentKE": _number(turbulent_energy),
        "turbulentOmega": _number(turbulent_energy / (settings.EDDY_VISCOSITY_RATIO * settings.KINEMATIC_VISCOSITY)),
        "referenceArea": _number(geometry.reference_area),
        "referenceLength": _number(reference_length(geometry)),
        "centreOfRotation": _vector(centre_of_rotation(geometry)),
    }
    for axis, low, high in zip("xyz", minimum, maximum, strict=True):
        entries[f"{axis}Min"] = _number(low)
        entries[f"{axis}Max"] = _number(high)
        entries[f"{axis}Cells"] = str(max(1, round((high - low) / mesh.base_cell)))
    entries |= {
        "featureLevel": str(mesh.feature_level),
        "surfaceLevels": f"({mesh.surface_levels[0]} {mesh.surface_levels[1]})",
        "underbodyLevel": str(mesh.underbody_level),
        "nearLevel": str(mesh.near_level),
        "wakeLevel": str(mesh.wake_level),
        "surfaceLayers": str(mesh.surface_layers),
        "locationInMesh": _vector(_inside_point(minimum, maximum)),
        "cores": str(job.cores),
        "iterations": str(job.iterations),
        "checkpointSeconds": str(job.checkpoint_seconds),
        "streamlineSeeds": _points(streamline_seeds(geometry, mesh)),
        "wakePoints": _points(wake_points(wake_grid(geometry))),
    }
    lines = [f"{name} {value};" for name, value in entries.items()]
    lines.extend(_box_entry(name, box) for name, box in _refinement_boxes(geometry).items())
    lines.extend(
        f"{name}\n{{\n    origin {_vector(wheel.center)};\n    axis {_vector(wheel.axis)};\n"
        f"    omega {_number(wheel_omega(wheel, geometry.ground_height))};\n}}"
        for name, wheel in geometry.wheels.items()
    )
    return "\n".join(lines) + "\n"


def _refinement_boxes(geometry: Geometry) -> dict[str, Box]:
    (x0, y0, _), (x1, y1, z1) = geometry.surface.minimum, geometry.surface.maximum
    ground = geometry.ground_height
    return {
        "underbodyBox": _box(x0, y0, x1, y1, ground, ground + settings.UNDERBODY_HEIGHT, settings.UNDERBODY_MARGINS),
        "nearBox": _box(x0, y0, x1, y1, ground, z1 + settings.NEAR_TOP_MARGIN, settings.NEAR_MARGINS),
        "wakeBox": _box(x0, y0, x1, y1, ground, z1 + settings.WAKE_TOP_MARGIN, settings.WAKE_MARGINS),
    }


def _box(x0: float, y0: float, x1: float, y1: float, z0: float, z1: float, margins: BoxMargins) -> Box:
    return (
        (x0 - margins.upstream, y0 - margins.lateral, z0),
        (x1 + margins.downstream, y1 + margins.lateral, z1),
    )


def _inside_point(minimum: Vector, maximum: Vector) -> Vector:
    x, y, z = settings.LOCATION_IN_MESH_OFFSET
    return (minimum[0] + x, minimum[1] + y, maximum[2] - z)


def _box_entry(name: str, box: Box) -> str:
    return f"{name}\n{{\n    min {_vector(box[0])};\n    max {_vector(box[1])};\n}}"


def _linear_space(start: float, end: float, count: int) -> list[float]:
    return [start + (end - start) * index / (count - 1) for index in range(count)]


def _number(value: float) -> str:
    return f"{value:.10g}"


def _vector(values: Vector) -> str:
    return f"({' '.join(_number(value) for value in values)})"


def _points(points: Iterable[Vector]) -> str:
    return "(\n" + "\n".join(f"    {_vector(point)}" for point in points) + "\n)"
