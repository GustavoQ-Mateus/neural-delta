import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

WHEEL_NAMES = ("wheel_front_left", "wheel_front_right", "wheel_rear_left", "wheel_rear_right")
SOLID_NAMES = ("body", *WHEEL_NAMES)

Vector = tuple[float, float, float]


class GeometryError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Wheel:
    center: Vector
    radius: float
    axis: Vector


@dataclass(frozen=True, slots=True)
class Surface:
    minimum: Vector
    maximum: Vector
    solids: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Geometry:
    version: str
    regulation_edition: str
    reference_area: float
    ground_height: float
    wheels: dict[str, Wheel]
    stl_path: Path
    stl_sha256: str
    surface: Surface


def load_geometry(geometry_file: Path, mode: str) -> Geometry:
    document: Any = json.loads(geometry_file.read_text(encoding="utf-8"))
    try:
        stl = document["modes"][mode]["stl"]
        stl_path = geometry_file.parent / str(stl["path"])
        expected_sha256 = str(stl["sha256"])
        wheels = {name: _wheel(document["wheels"][name]) for name in WHEEL_NAMES}
        version = str(document["geometry_version"])
        regulation_edition = str(document["regulation_edition"])
        reference_area = float(document["reference_area"])
        ground_height = float(document["ground_height"])
    except KeyError as missing:
        raise GeometryError(f"{geometry_file.name} has no entry {missing}") from missing
    content = stl_path.read_bytes()
    actual_sha256 = hashlib.sha256(content).hexdigest()
    if actual_sha256 != expected_sha256:
        raise GeometryError(f"{stl_path.name} does not match the SHA-256 in {geometry_file.name}")
    return Geometry(
        version=version,
        regulation_edition=regulation_edition,
        reference_area=reference_area,
        ground_height=ground_height,
        wheels=wheels,
        stl_path=stl_path,
        stl_sha256=actual_sha256,
        surface=read_ascii_stl(content),
    )


def read_ascii_stl(content: bytes) -> Surface:
    try:
        text = content.decode("ascii")
    except UnicodeDecodeError as error:
        raise GeometryError("the STL must be ASCII, binary STL does not keep solid names") from error
    solids: list[str] = []
    minimum = [float("inf")] * 3
    maximum = [float("-inf")] * 3
    for line in text.splitlines():
        words = line.split()
        if not words:
            continue
        if words[0] == "solid" and len(words) > 1:
            solids.append(words[1])
        elif words[0] == "vertex":
            for index, word in enumerate(words[1:4]):
                value = float(word)
                minimum[index] = min(minimum[index], value)
                maximum[index] = max(maximum[index], value)
    if sorted(solids) != sorted(SOLID_NAMES):
        raise GeometryError(f"the STL needs exactly the solids {', '.join(SOLID_NAMES)}, found {solids}")
    return Surface(
        minimum=(minimum[0], minimum[1], minimum[2]),
        maximum=(maximum[0], maximum[1], maximum[2]),
        solids=tuple(solids),
    )


def _wheel(entry: Any) -> Wheel:
    return Wheel(center=_vector(entry["center"]), radius=float(entry["radius"]), axis=_vector(entry["axis"]))


def _vector(values: Any) -> Vector:
    x, y, z = (float(value) for value in values)
    return (x, y, z)
