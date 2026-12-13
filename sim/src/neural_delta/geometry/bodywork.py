import math
from dataclasses import dataclass

from build123d import Edge, Face, Plane, Solid, Vector, Wire
from build123d.geometry import VectorLike

from neural_delta.geometry import design
from neural_delta.geometry.floor import underside_height
from neural_delta.geometry.solids import mirrored

XF = design.FRONT_AXLE_X
XR = design.REAR_AXLE_X
XA = design.SURVIVAL_CELL_FRONT_X
XC = design.COCKPIT_REAR_X
SECTION_POINTS = 28
SQUARENESS = 3.2
FLOOR_OVERLAP = 10.0
COCKPIT_LENGTH = 750.0
COCKPIT_HALF_WIDTH = 230.0
COCKPIT_FLOOR_HEIGHT = 450.0
FRONT_ARM_ENDS = (
    ((XF - 200, 140, 420), (XF - 20, 430)),
    ((XF + 250, 160, 430), (XF + 20, 430)),
    ((XF - 230, 130, 295), (XF - 12, 180)),
    ((XF + 220, 150, 335), (XF + 12, 180)),
)
REAR_ARM_ENDS = (
    ((XR - 260, 100, 380), (XR - 20, 420)),
    ((XR + 150, 70, 370), (XR + 20, 420)),
    ((XR - 260, 100, 200), (XR - 12, 205)),
    ((XR + 150, 70, 215), (XR + 12, 205)),
)
ARM_HALF_CHORD = 32.0
ARM_HALF_THICKNESS = 11.0


@dataclass(frozen=True, slots=True)
class Station:
    x: float
    half_width: float
    bottom: float
    top: float
    center_y: float = 0.0


def bodywork_parts() -> tuple[Solid, ...]:
    sidepod = _sidepod()
    arms = tuple(_arms())
    return (
        _chassis(),
        _engine_cover(),
        sidepod,
        mirrored(sidepod),
        *_driver(),
        *_halo(),
        *arms,
        *(mirrored(arm) for arm in arms),
    )


def front_arm_end_y() -> float:
    return design.FRONT_WHEEL_ORIGIN_Y - design.SUSPENSION_CLEARANCE


def rear_arm_end_y() -> float:
    return design.REAR_WHEEL_ORIGIN_Y - design.SUSPENSION_CLEARANCE


def _chassis() -> Solid:
    tail_start = XR - 640
    stations = [
        Station(XF - 1150, 55, 225, 300),
        Station(XF - 900, 115, 210, 375),
        Station(XF - 500, 170, 215, 465),
        Station(XA, 215, 240, 560),
        Station(XF + 345, 250, 300, 600),
        Station(XF + 430, 255, 8, 610),
        Station(XF + 1100, 300, 12, 645),
        Station(XC, 330, 12, 660),
        Station(XR - 1050, 270, 12, 560),
        Station(tail_start, 215, underside_height(tail_start) + FLOOR_OVERLAP, 470),
        Station(XR - 300, 170, underside_height(XR - 300) + FLOOR_OVERLAP, 445),
        Station(XR, 140, underside_height(XR) + FLOOR_OVERLAP, 430),
        Station(XR + 280, 105, underside_height(XR + 280) + FLOOR_OVERLAP, 400),
    ]
    opening_plane = Plane(origin=(XC - COCKPIT_LENGTH / 2, 0, COCKPIT_FLOOR_HEIGHT))
    opening = Face(Wire.make_ellipse(COCKPIT_LENGTH / 2, COCKPIT_HALF_WIDTH, opening_plane))
    body = _loft(stations)
    return max((body - Solid.extrude(opening, (0, 0, 500))).solids(), key=lambda solid: solid.volume)


def _engine_cover() -> Solid:
    return _loft(
        [
            Station(XC + 20, 125, 420, 950),
            Station(XC + 220, 165, 380, 930),
            Station(XC + 600, 185, 300, 800),
            Station(XR - 600, 150, 300, 640),
            Station(XR, 100, 330, 500),
            Station(XR + 260, 90, 320, 420),
        ]
    )


def _sidepod() -> Solid:
    return _loft(
        [
            Station(XF + 1500, 190, 250, 520, center_y=370),
            Station(XF + 2000, 220, 190, 545, center_y=380),
            Station(XR - 800, 160, 80, 440, center_y=330),
            Station(XR - 500, 90, 75, 330, center_y=220),
        ]
    )


def _driver() -> tuple[Solid, Solid]:
    helmet_center = (XC - 260, 0, 640)
    torso = Solid.make_cylinder(95, 220, Plane(origin=(XC - 250, 0, 420)))
    helmet = Solid.make_sphere(135, Plane(origin=helmet_center))
    return torso, helmet


def _halo() -> tuple[Solid, Solid]:
    path = Edge.make_spline(
        [
            Vector(XC + 40, 255, 585),
            Vector(XC - 260, 290, 755),
            Vector(XC - 640, 215, 790),
            Vector(XC - 820, 0, 795),
            Vector(XC - 640, -215, 790),
            Vector(XC - 260, -290, 755),
            Vector(XC + 40, -255, 585),
        ]
    )
    profile = Face(Wire.make_circle(24, Plane(origin=path.position_at(0), z_dir=path.tangent_at(0))))
    hoop = Solid.sweep(profile, path)
    pillar_base = Vector(XC - 880, 0, 540)
    pillar_direction = Vector(XC - 820, 0, 795) - pillar_base
    pillar = Solid.make_cylinder(22, pillar_direction.length, Plane(origin=pillar_base, z_dir=pillar_direction))
    return hoop, pillar


def _arms() -> list[Solid]:
    ends = [(front_arm_end_y(), arm) for arm in FRONT_ARM_ENDS]
    ends += [(rear_arm_end_y(), arm) for arm in REAR_ARM_ENDS]
    return [_arm(start, (outboard[0], end_y, outboard[1])) for end_y, (start, outboard) in ends]


def _arm(start: tuple[float, float, float], end: tuple[float, float, float]) -> Solid:
    section = Face(
        Wire.make_ellipse(ARM_HALF_CHORD, ARM_HALF_THICKNESS, Plane(origin=start, z_dir=(0, -1, 0), x_dir=(1, 0, 0)))
    )
    return Solid.extrude(section, Vector(end) - Vector(start))


def _loft(stations: list[Station]) -> Solid:
    return Solid.loft([_cross_section(station) for station in stations], ruled=True)


def _cross_section(station: Station) -> Wire:
    center_z = (station.top + station.bottom) / 2
    half_height = (station.top - station.bottom) / 2
    points: list[VectorLike] = [
        Vector(
            station.x,
            station.center_y + station.half_width * _superellipse(math.cos(2 * math.pi * index / SECTION_POINTS)),
            center_z + half_height * _superellipse(math.sin(2 * math.pi * index / SECTION_POINTS)),
        )
        for index in range(SECTION_POINTS)
    ]
    return Wire([Edge.make_spline(points, periodic=True)])


def _superellipse(value: float) -> float:
    return math.copysign(abs(value) ** (2 / SQUARENESS), value)
