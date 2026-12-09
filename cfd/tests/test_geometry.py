import json
from collections import Counter
from pathlib import Path

import pytest

from nd_cfd.geometry import SOLID_NAMES, GeometryError, load_geometry, read_ascii_stl
from test_body.generate import box_triangles, wheel_centres, wheel_triangles


def test_geometry_file_of_a_mode_loads_with_the_five_solids(geometry_file: Path) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")

    assert sorted(geometry.surface.solids) == sorted(SOLID_NAMES)
    assert geometry.stl_path.name == "CORNER_MODE.stl"


def test_stl_that_differs_from_its_hash_is_rejected(geometry_file: Path) -> None:
    stl = geometry_file.parent / "CORNER_MODE.stl"
    stl.write_bytes(stl.read_bytes() + b"\n")

    with pytest.raises(GeometryError, match="SHA-256"):
        load_geometry(geometry_file, "CORNER_MODE")


def test_geometry_without_ground_height_is_rejected(geometry_file: Path) -> None:
    document = json.loads(geometry_file.read_text(encoding="utf-8"))
    del document["ground_height"]
    geometry_file.write_text(json.dumps(document), encoding="utf-8")

    with pytest.raises(GeometryError, match="ground_height"):
        load_geometry(geometry_file, "CORNER_MODE")


def test_binary_stl_is_rejected() -> None:
    content = bytes(80) + b"\xff\xff\xff\xff"

    with pytest.raises(GeometryError, match="ASCII"):
        read_ascii_stl(content)


def test_stl_missing_a_wheel_solid_is_rejected() -> None:
    content = b"solid body\nendsolid body\n"

    with pytest.raises(GeometryError, match="exactly the solids"):
        read_ascii_stl(content)


@pytest.mark.parametrize(
    "triangles",
    [box_triangles((0.0, 0.0, 0.0), (1.0, 1.0, 1.0)), wheel_triangles(wheel_centres()["wheel_front_left"])],
)
def test_test_body_solid_is_closed_with_consistent_orientation(triangles: list[tuple[tuple[float, ...], ...]]) -> None:
    edges = Counter((triangle[i], triangle[(i + 1) % 3]) for triangle in triangles for i in range(3))

    assert set(edges.values()) == {1}
    assert all((end, start) in edges for start, end in edges)
