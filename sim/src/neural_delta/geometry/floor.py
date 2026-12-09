from itertools import pairwise

from build123d import Solid, Wire

from neural_delta.geometry import design
from neural_delta.geometry.solids import mirrored, prism_along_y, prism_along_z

XF = design.FRONT_AXLE_X
XR = design.REAR_AXLE_X
THICKNESS = 20.0
UNDERSIDE_PROFILE = (
    (XF + 500, 2.0),
    (XF + 1250, 2.0),
    (XR - 1050, 2.0),
    (XR - 640, 52.0),
    (XR - 525, 55.0),
    (XR + 300, 168.0),
)
HALF_WIDTH_PROFILE = (
    (XF + 500, 70.0),
    (XF + 1250, 335.0),
    (XR - 1050, 345.0),
    (XR - 640, 340.0),
    (XR - 525, 340.0),
    (XR + 300, 340.0),
)
EDGE_UNDERSIDE_HEIGHTS = (52.0, 55.0)
FLAT_HALF_WIDTH = 250.0
STEP_HALF_WIDTH = 300.0
FENCE_END_TAPER = 80.0


def underside_height(x: float) -> float:
    return _interpolate(UNDERSIDE_PROFILE, x)


def floor_parts() -> tuple[Solid, ...]:
    half_parts = (_outer_edge(), _foot(), _board(), _sidewall(), _fence())
    return (_main_floor(), *half_parts, *(mirrored(part) for part in half_parts))


def _main_floor() -> Solid:
    stations = [x for x, _ in HALF_WIDTH_PROFILE]
    return Solid.loft([_section(x) for x in stations], ruled=True)


def _section(x: float) -> Wire:
    half_width = _interpolate(HALF_WIDTH_PROFILE, x)
    center = underside_height(x)
    step = max(center, EDGE_UNDERSIDE_HEIGHTS[0])
    edge = max(center, EDGE_UNDERSIDE_HEIGHTS[1])
    flat_width = min(FLAT_HALF_WIDTH, half_width * 0.7)
    step_width = min(STEP_HALF_WIDTH, half_width * 0.85)
    right = [(flat_width, center), (step_width, step), (half_width, edge)]
    underside = [(-y, z) for y, z in reversed(right)] + right
    topside = [(y, z + THICKNESS) for y, z in reversed(underside)]
    return Wire.make_polygon([(x, y, z) for y, z in underside + topside])


def _outer_edge() -> Solid:
    plan = [
        (XF + 1150, 320),
        (XF + 1150, 660),
        (XF + 1500, 690),
        (XR - 640, 690),
        (XR - 420, 500),
        (XR - 420, 350),
        (XR - 530, 350),
        (XR - 640, 320),
    ]
    return prism_along_z(plan, 55, 68)


def _foot() -> Solid:
    plan = [(XF + 660, 665), (XF + 660, 880), (XF + 820, 880), (XF + 1335, 752), (XF + 1335, 635)]
    return prism_along_z(plan, 60, 72)


def _board() -> Solid:
    plan = [(XF + 720, 835), (XF + 720, 850), (XF + 1300, 748), (XF + 1300, 733)]
    return prism_along_z(plan, 70, 225)


def _sidewall() -> Solid:
    side = [(XR - 320, 90), (XR + 270, 168), (XR + 270, 215), (XR - 320, 165)]
    return prism_along_y(side, 336, 353)


def _fence() -> Solid:
    start, end = XR - 310, XR + 130
    side = [
        (start, underside_height(start) - 45),
        (end, underside_height(end) - 60),
        (end - FENCE_END_TAPER, underside_height(end - FENCE_END_TAPER) + 6),
        (start, underside_height(start) + 6),
    ]
    return prism_along_y(side, 215, 225)


def _interpolate(profile: tuple[tuple[float, float], ...], x: float) -> float:
    if x <= profile[0][0]:
        return profile[0][1]
    for (start_x, start_value), (end_x, end_value) in pairwise(profile):
        if x <= end_x:
            return start_value + (end_value - start_value) * (x - start_x) / (end_x - start_x)
    return profile[-1][1]
