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
    main_center = _section_ending_at(0.0, design.FRONT_MAIN_CENTER_TRAILING_EDGE, design.FRONT_MAIN_CENTER)
    main_step = _section_ending_at(
        design.FRONT_FLAP_INBOARD_Y, design.FRONT_MAIN_CENTER_TRAILING_EDGE, design.FRONT_MAIN_CENTER
    )
    main_tip = _section_ending_at(
        design.FRONT_MAIN_HALF_SPAN, design.FRONT_MAIN_TIP_TRAILING_EDGE, design.FRONT_MAIN_TIP
    )
    main = _full_span((main_center, main_step, main_tip))
    first_rise, second_rise = design.FRONT_FLAP_RISES
    first = tuple(
        _section_after(y, previous, design.FRONT_SLOT_OVERLAP, first_rise, profile)
        for y, previous, profile in zip(
            (design.FRONT_FLAP_INBOARD_Y, design.FRONT_FLAP_OUTBOARD_Y),
            (main_step, main_tip),
            design.FRONT_FIRST_FLAP,
            strict=True,
        )
    )
    second = tuple(
        _section_after(section.y, section, design.FRONT_SLOT_OVERLAP, second_rise, profile)
        for section, profile in zip(first, design.FRONT_SECOND_FLAP, strict=True)
    )
    flaps = [_loft(list(first)), _loft(list(second))]
    if mode is AeroMode.STRAIGHT_MODE:
        flaps = [_front_flap_in_straight_mode(flap, first) for flap in flaps]
    elements = (main, *flaps, *(mirrored(flap) for flap in flaps))
    return Wing(elements=elements, structure=(*_front_endplates(), *_front_pylons()))


def rear_wing(mode: AeroMode) -> Wing:
    main_center = _section_ending_at(0.0, design.REAR_MAIN_CENTER_TRAILING_EDGE, design.REAR_MAIN_CENTER)
    main_step = _section_ending_at(
        design.REAR_CENTER_HALF_SPAN, design.REAR_MAIN_CENTER_TRAILING_EDGE, design.REAR_MAIN_CENTER
    )
    main_tip = _section_ending_at(design.REAR_HALF_SPAN, design.REAR_MAIN_TIP_TRAILING_EDGE, design.REAR_MAIN_TIP)
    main = _full_span((main_center, main_step, main_tip))
    full_flap = _full_span(
        tuple(
            _section_after(previous.y, previous, design.REAR_SLOT_OVERLAP, design.REAR_FLAP_RISE, profile)
            for previous, profile in (
                (main_center, design.REAR_FLAP_CENTER),
                (main_step, design.REAR_FLAP_CENTER),
                (main_tip, design.REAR_FLAP_TIP),
            )
        )
    )
    rotating = _spanwise_slice(full_flap, -design.REAR_FLAP_ROTATING_HALF_SPAN, design.REAR_FLAP_ROTATING_HALF_SPAN)
    fixed_tip = _spanwise_slice(full_flap, design.REAR_FLAP_TIP_INBOARD_Y, design.REAR_HALF_SPAN)
    if mode is AeroMode.STRAIGHT_MODE:
        axis_x, axis_z = design.REAR_FLAP_AXIS
        axis = Axis((axis_x, 0, axis_z), (0, 1, 0))
        rotating = rotating.rotate(axis, design.STRAIGHT_MODE_REAR_FLAP_REDUCTION_DEGREES)
    return Wing(
        elements=(main, rotating, fixed_tip, mirrored(fixed_tip)),
        structure=(*_rear_endplates(), *_rear_pylons()),
    )


def _spanwise_slice(element: Solid, y_start: float, y_end: float) -> Solid:
    return single_solid(element & box((XR, XR + 700), (y_start, y_end), (700, 950)))


def _full_span(right_half: tuple[Section, ...]) -> Solid:
    left_half = (section.mirrored() for section in reversed(right_half[1:]))
    return _loft([*left_half, *right_half])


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


def _section_ending_at(y: float, trailing_edge: tuple[float, float], profile: design.AirfoilSection) -> Section:
    radians = math.radians(profile.incidence_degrees)
    return Section(
        y=y,
        leading_edge_x=trailing_edge[0] - profile.chord * math.cos(radians),
        leading_edge_z=trailing_edge[1] - profile.chord * math.sin(radians),
        chord=profile.chord,
        incidence_degrees=profile.incidence_degrees,
    )


def _section_after(
    y: float,
    previous: Section,
    overlap: float,
    rise: float,
    profile: design.AirfoilSection,
) -> Section:
    trailing_x, trailing_z = previous.trailing_edge
    return Section(y, trailing_x - overlap, trailing_z + rise, profile.chord, profile.incidence_degrees)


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
