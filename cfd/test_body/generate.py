import argparse
import hashlib
import json
import math
from pathlib import Path

GEOMETRY_VERSION = "test-body"
REGULATION_EDITION = "none, test body"
REFERENCE_AREA = 1.2
GROUND_HEIGHT = -0.045
GROUND_PENETRATION = 0.005
UNCUT_PENETRATION = 0.01
WHEEL_RADIUS = 0.36
WHEEL_WIDTH = 0.3
WHEEL_AXIS = (0.0, -1.0, 0.0)
WHEEL_SEGMENTS = 64
WHEEL_TRACK_HALF = 0.8
FRONT_AXLE_X = 0.0
REAR_AXLE_X = 3.4
BODY_MINIMUM = (-0.8, -0.45, 0.02)
BODY_MAXIMUM = (4.2, 0.45, 0.6)
MODE_BODY_HEIGHTS = {"CORNER_MODE": 0.6, "STRAIGHT_MODE": 0.55}

Point = tuple[float, float, float]
Triangle = tuple[Point, Point, Point]


def wheel_centres() -> dict[str, Point]:
    centre_z = GROUND_HEIGHT - UNCUT_PENETRATION + WHEEL_RADIUS
    return {
        "wheel_front_left": (FRONT_AXLE_X, -WHEEL_TRACK_HALF, centre_z),
        "wheel_front_right": (FRONT_AXLE_X, WHEEL_TRACK_HALF, centre_z),
        "wheel_rear_left": (REAR_AXLE_X, -WHEEL_TRACK_HALF, centre_z),
        "wheel_rear_right": (REAR_AXLE_X, WHEEL_TRACK_HALF, centre_z),
    }


def box_triangles(minimum: Point, maximum: Point) -> list[Triangle]:
    x0, y0, z0 = minimum
    x1, y1, z1 = maximum
    corners = [
        (x0, y0, z0),
        (x1, y0, z0),
        (x1, y1, z0),
        (x0, y1, z0),
        (x0, y0, z1),
        (x1, y0, z1),
        (x1, y1, z1),
        (x0, y1, z1),
    ]
    quads = [(0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (3, 0, 4, 7)]
    triangles: list[Triangle] = []
    for a, b, c, d in quads:
        triangles.append((corners[a], corners[b], corners[c]))
        triangles.append((corners[a], corners[c], corners[d]))
    return triangles


def wheel_triangles(centre: Point) -> list[Triangle]:
    cx, cy, cz = centre
    flat_z = GROUND_HEIGHT - GROUND_PENETRATION

    def rim(index: int, y: float) -> Point:
        angle = 2.0 * math.pi * index / WHEEL_SEGMENTS
        x = cx + WHEEL_RADIUS * math.cos(angle)
        z = max(cz + WHEEL_RADIUS * math.sin(angle), flat_z)
        return (x, y, z)

    inner = cy - WHEEL_WIDTH / 2.0
    outer = cy + WHEEL_WIDTH / 2.0
    triangles: list[Triangle] = []
    for index in range(WHEEL_SEGMENTS):
        following = (index + 1) % WHEEL_SEGMENTS
        a, b = rim(index, inner), rim(following, inner)
        c, d = rim(index, outer), rim(following, outer)
        triangles.append((a, c, d))
        triangles.append((a, d, b))
        triangles.append(((cx, inner, cz), a, b))
        triangles.append(((cx, outer, cz), d, c))
    return triangles


def solid_text(name: str, triangles: list[Triangle]) -> str:
    lines = [f"solid {name}"]
    for triangle in triangles:
        lines.append("  facet normal 0 0 0")
        lines.append("    outer loop")
        lines.extend(f"      vertex {x:.6f} {y:.6f} {z:.6f}" for x, y, z in triangle)
        lines.append("    endloop")
        lines.append("  endfacet")
    lines.append(f"endsolid {name}")
    return "\n".join(lines) + "\n"


def stl_text(body_height: float) -> str:
    body_maximum = (BODY_MAXIMUM[0], BODY_MAXIMUM[1], body_height)
    solids = [solid_text("body", box_triangles(BODY_MINIMUM, body_maximum))]
    solids.extend(solid_text(name, wheel_triangles(centre)) for name, centre in wheel_centres().items())
    return "".join(solids)


def write_test_body(directory: Path) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    modes: dict[str, object] = {}
    for mode, body_height in MODE_BODY_HEIGHTS.items():
        content = stl_text(body_height).encode("ascii")
        (directory / f"{mode}.stl").write_bytes(content)
        modes[mode] = {"stl": {"path": f"{mode}.stl", "sha256": hashlib.sha256(content).hexdigest()}}
    geometry = {
        "geometry_version": GEOMETRY_VERSION,
        "regulation_edition": REGULATION_EDITION,
        "reference_area": REFERENCE_AREA,
        "ground_height": GROUND_HEIGHT,
        "wheels": {
            name: {"center": list(centre), "radius": WHEEL_RADIUS, "axis": list(WHEEL_AXIS)}
            for name, centre in wheel_centres().items()
        },
        "modes": modes,
    }
    target = directory / "geometry.json"
    target.write_text(json.dumps(geometry, indent=2) + "\n", encoding="utf-8")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Write the test body used only to exercise the CFD case")
    parser.add_argument("output", type=Path)
    write_test_body(parser.parse_args().output)


if __name__ == "__main__":
    main()
