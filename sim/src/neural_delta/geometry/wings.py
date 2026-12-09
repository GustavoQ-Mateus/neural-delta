import math
from collections.abc import Sequence
from dataclasses import dataclass

from build123d import Axis, Edge, Solid, Wire
from build123d.geometry import VectorLike

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry import design
from neural_delta.geometry.solids import box, fuse_into_one, mirrored, prism_along_x, prism_along_y, single_solid
from neural_delta.geometry.volumes import rear_wing_endplate_body

XF = design.FRONT_AXLE_X
XR = design.REAR_AXLE_X
CHORD_POINTS = 18
FRONT_MAIN_HALF_SPAN = 660.0
FRONT_FLAP_INBOARD_Y = 130.0
FRONT_FLAP_OUTBOARD_Y = 660.0
FRONT_SLOT_OVERLAP = 8.0
FRONT_FLAP_RISE = (15.0, 13.0)
REAR_HALF_SPAN = 560.0
REAR_FLAP_ROTATING_HALF_SPAN = 533.0
REAR_FLAP_TIP_INBOARD_Y = 531.0
REAR_FLAP_AXIS = (XR + 497.0, 857.0)
REAR_SLOT_OVERLAP = 10.0
REAR_FLAP_RISE = 14.5


@dataclass(frozen=True, slots=True)
class Section:
    y: float
    leading_edge_x: float
    leading_edge_z: float
    chord: float
    incidence_degrees: float

    @property
    def trailing_edge(self) -> tuple[float, float]:
        incidence = math.radians(self.incidence_degrees)
        return (
            self.leading_edge_x + self.chord * math.cos(incidence),
            self.leading_edge_z + self.chord * math.sin(incidence),
        )

    def mirrored(self) -> Section:
        return Section(-self.y, self.leading_edge_x, self.leading_edge_z, self.chord, self.incidence_degrees)


@dataclass(frozen=True, slots=True)
class Wing:
    elements: tuple[Solid, ...]
    structure: tuple[Solid, ...]


def front_wing(mode: AeroMode) -> Wing:
    main_inner = _section_ending_at(0.0, (XF - 955, 125), chord=280, incidence=5)
    main_step = _section_ending_at(FRONT_FLAP_INBOARD_Y, (XF - 955, 125), chord=280, incidence=5)
    main_outer = _section_ending_at(FRONT_MAIN_HALF_SPAN, (XF - 770, 172), chord=220, incidence=8)
    main_right = (main_inner, main_step, main_outer)
    main = _loft([*(section.mirrored() for section in reversed(main_right[1:])), *main_right])
    first = (
        _section_after(FRONT_FLAP_INBOARD_Y, main_step, FRONT_SLOT_OVERLAP, FRONT_FLAP_RISE[0], 120, 18),
        _section_after(FRONT_FLAP_OUTBOARD_Y, main_outer, FRONT_SLOT_OVERLAP, FRONT_FLAP_RISE[0], 130, 20),
    )
    second = tuple(
        _section_after(section.y, section, FRONT_SLOT_OVERLAP, FRONT_FLAP_RISE[1], chord, incidence)
        for section, chord, incidence in zip(first, (68, 70), (27, 22), strict=True)
    )
    flaps = [_loft(list(first)), _loft(list(second))]
    if mode is AeroMode.STRAIGHT_MODE:
        flaps = [_front_flap_in_straight_mode(flap, first) for flap in flaps]
    elements = (main, *flaps, *(mirrored(flap) for flap in flaps))
    return Wing(elements=elements, structure=(*_front_endplates(), *_front_pylons()))


def rear_wing(mode: AeroMode) -> Wing:
    main_center = _section_ending_at(0.0, (XR + 430, 815), chord=250, incidence=14)
    main_step = _section_ending_at(150.0, (XR + 430, 815), chord=250, incidence=14)
    main_tip = _section_ending_at(REAR_HALF_SPAN, (XR + 440, 836), chord=190, incidence=4)
    main_right = (main_center, main_step, main_tip)
    main = _loft([*(section.mirrored() for section in reversed(main_right[1:])), *main_right])
    flap_right = (
        _section_after(0.0, main_center, REAR_SLOT_OVERLAP, REAR_FLAP_RISE, 130, 20),
        _section_after(150.0, main_step, REAR_SLOT_OVERLAP, REAR_FLAP_RISE, 130, 20),
        _section_after(REAR_HALF_SPAN, main_tip, REAR_SLOT_OVERLAP, REAR_FLAP_RISE, 100, 14),
    )
    full_flap = _loft([*(section.mirrored() for section in reversed(flap_right[1:])), *flap_right])
    rotating = single_solid(
        full_flap & box((XR, XR + 700), (-REAR_FLAP_ROTATING_HALF_SPAN, REAR_FLAP_ROTATING_HALF_SPAN), (700, 950))
    )
    fixed_tip = single_solid(full_flap & box((XR, XR + 700), (REAR_FLAP_TIP_INBOARD_Y, REAR_HALF_SPAN), (700, 950)))
    if mode is AeroMode.STRAIGHT_MODE:
        axis = Axis((REAR_FLAP_AXIS[0], 0, REAR_FLAP_AXIS[1]), (0, 1, 0))
        rotating = rotating.rotate(axis, design.STRAIGHT_MODE_REAR_FLAP_REDUCTION_DEGREES)
    return Wing(
        elements=(main, rotating, fixed_tip, mirrored(fixed_tip)),
        structure=(*_rear_endplates(), *_rear_pylons()),
    )


def _front_flap_in_straight_mode(flap: Solid, primary: Sequence[Section]) -> Solid:
    inboard, outboard = primary
    origin = (inboard.leading_edge_x, inboard.y, inboard.leading_edge_z)
    direction = (
        outboard.leading_edge_x - inboard.leading_edge_x,
        outboard.y - inboard.y,
        outboard.leading_edge_z - inboard.leading_edge_z,
    )
    return flap.rotate(Axis(origin, direction), design.STRAIGHT_MODE_FRONT_FLAP_REDUCTION_DEGREES)


def _front_endplates() -> tuple[Solid, Solid]:
    side = [(XF - 1015, 114), (XF - 480, 114), (XF - 480, 300), (XF - 720, 310), (XF - 1015, 250)]
    plate = prism_along_y(side, 645, 675)
    return plate, mirrored(plate)


def _front_pylons() -> tuple[Solid, Solid]:
    side = [(XF - 1120, 95), (XF - 1040, 95), (XF - 960, 260), (XF - 1080, 260)]
    pylon = prism_along_y(side, 35, 50)
    return pylon, mirrored(pylon)


def _rear_endplates() -> tuple[Solid, Solid]:
    section = [(352, 262), (372, 262), (372, 372), (570, 675), (570, 878), (550, 878), (550, 690), (352, 420)]
    side = [
        (XR + 385, 262),
        (XR + 560, 285),
        (XR + 640, 700),
        (XR + 620, 878),
        (XR + 180, 878),
        (XR + 180, 700),
    ]
    plate = single_solid(
        prism_along_x(section, XR + 150, XR + 750) & prism_along_y(side, 340, 580) & rear_wing_endplate_body()
    )
    return plate, mirrored(plate)


def _rear_pylons() -> tuple[Solid, Solid]:
    side = [(XR + 190, 340), (XR + 330, 340), (XR + 330, 780), (XR + 230, 780)]
    pylon = prism_along_y(side, 60, 78)
    return pylon, mirrored(pylon)


def _section_ending_at(y: float, trailing_edge: tuple[float, float], *, chord: float, incidence: float) -> Section:
    radians = math.radians(incidence)
    return Section(
        y=y,
        leading_edge_x=trailing_edge[0] - chord * math.cos(radians),
        leading_edge_z=trailing_edge[1] - chord * math.sin(radians),
        chord=chord,
        incidence_degrees=incidence,
    )


def _section_after(y: float, previous: Section, overlap: float, rise: float, chord: float, incidence: float) -> Section:
    trailing_x, trailing_z = previous.trailing_edge
    return Section(y, trailing_x - overlap, trailing_z + rise, chord, incidence)


def _loft(sections: list[Section]) -> Solid:
    return fuse_into_one([Solid.loft([_airfoil_wire(section) for section in sections], ruled=True)])


def _airfoil_wire(section: Section) -> Wire:
    upper, lower = _inverted_airfoil(section.chord)
    incidence = math.radians(section.incidence_degrees)

    def place(point: tuple[float, float]) -> tuple[float, float, float]:
        along, normal = point
        return (
            section.leading_edge_x + along * math.cos(incidence) - normal * math.sin(incidence),
            section.y,
            section.leading_edge_z + along * math.sin(incidence) + normal * math.cos(incidence),
        )

    upper_points: list[VectorLike] = [place(point) for point in upper]
    lower_points: list[VectorLike] = [place(point) for point in reversed(lower)]
    return Wire(
        [
            Edge.make_spline(upper_points),
            Edge.make_line(upper_points[-1], lower_points[0]),
            Edge.make_spline(lower_points),
        ]
    )


def _inverted_airfoil(chord: float) -> tuple[list[tuple[float, float]], list[tuple[float, float]]]:
    stations = [(1 - math.cos(math.pi * index / CHORD_POINTS)) / 2 for index in range(CHORD_POINTS + 1)]
    upper: list[tuple[float, float]] = []
    lower: list[tuple[float, float]] = []
    for station in stations:
        camber = _naca_camber(station)
        half_thickness = _naca_half_thickness(station)
        upper.append((station * chord, (-camber + half_thickness) * chord))
        lower.append((station * chord, (-camber - half_thickness) * chord))
    return upper, lower


def _naca_camber(station: float) -> float:
    ratio = design.WING_CAMBER_RATIO
    position = design.WING_CAMBER_POSITION
    if station < position:
        return ratio / position**2 * (2 * position * station - station**2)
    return ratio / (1 - position) ** 2 * (1 - 2 * position + 2 * position * station - station**2)


def _naca_half_thickness(station: float) -> float:
    return (
        5
        * design.WING_THICKNESS_RATIO
        * (
            0.2969 * math.sqrt(station)
            - 0.1260 * station
            - 0.3516 * station**2
            + 0.2843 * station**3
            - 0.1015 * station**4
        )
    )
