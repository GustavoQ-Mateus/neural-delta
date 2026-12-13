from collections.abc import Sequence

from build123d import Face, Plane, Solid, Wire
from build123d.topology import Shape

Point2 = tuple[float, float]


def prism_along_x(points_yz: Sequence[Point2], x_start: float, x_end: float) -> Solid:
    face = Face(Wire.make_polygon([(x_start, y, z) for y, z in points_yz]))
    return Solid.extrude(face, (x_end - x_start, 0, 0))


def prism_along_y(points_xz: Sequence[Point2], y_start: float, y_end: float) -> Solid:
    face = Face(Wire.make_polygon([(x, y_start, z) for x, z in points_xz]))
    return Solid.extrude(face, (0, y_end - y_start, 0))


def prism_along_z(points_xy: Sequence[Point2], z_start: float, z_end: float) -> Solid:
    face = Face(Wire.make_polygon([(x, y, z_start) for x, y in points_xy]))
    return Solid.extrude(face, (0, 0, z_end - z_start))


def box(x_range: Point2, y_range: Point2, z_range: Point2) -> Solid:
    corner = Plane.XY.offset(z_range[0])
    solid = Solid.make_box(x_range[1] - x_range[0], y_range[1] - y_range[0], z_range[1] - z_range[0], corner)
    return solid.translate((x_range[0], y_range[0], 0))


def single_solid(shape: Shape) -> Solid:
    solids = shape.solids()
    if len(solids) != 1:
        raise ValueError(f"expected a single solid, got {len(solids)}")
    return solids[0]


def fuse_into_one(parts: Sequence[Solid]) -> Solid:
    return single_solid(parts[0].fuse(*parts[1:]))


def mirrored(part: Solid) -> Solid:
    return part.mirror(Plane.XZ)


def with_mirror(part: Solid) -> tuple[Solid, Solid]:
    return part, mirrored(part)
