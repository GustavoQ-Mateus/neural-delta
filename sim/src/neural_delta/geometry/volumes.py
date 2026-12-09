from build123d import Solid

from neural_delta.geometry import design
from neural_delta.geometry.solids import (
    box,
    fuse_into_one,
    mirrored,
    prism_along_x,
    prism_along_y,
    prism_along_z,
    single_solid,
)

XF = design.FRONT_AXLE_X
XR = design.REAR_AXLE_X


def front_wing_profiles() -> Solid:
    section = [(0, 60), (100, 60), (675, 115), (675, 275), (400, 300), (0, 200)]
    plan = [
        (XF - 1250, 0),
        (XF - 1250, 100),
        (XF - 1250 + 0.375 * 575, 675),
        (XF - 475, 675),
        (XF - 475, 440),
        (XF - 750, 0),
    ]
    half = single_solid(prism_along_x(section, XF - 1250, XF - 475) & prism_along_z(plan, 0, 400))
    return fuse_into_one([half, mirrored(half)])


def rear_wing_profiles() -> Solid:
    section = [(0, 725), (150, 725), (575, 785), (575, 880), (0, 880)]
    half = prism_along_x(section, XR + 165, XR + 630)
    return fuse_into_one([half, mirrored(half)])


def rear_wing_endplate_body() -> Solid:
    section = [(345, 250), (345, 425), (535, 700), (535, 880), (575, 880), (575, 675), (375, 375), (375, 250)]
    side = [
        (XR + 375, 250),
        (XR + 450, 250),
        (XR + 750, 325),
        (XR + 750, 625),
        (XR + 750, 880),
        (XR + 160, 880),
        (XR + 160, 700),
    ]
    return single_solid(prism_along_x(section, XR + 150, XR + 750) & prism_along_y(side, 340, 580))


def floor_body() -> Solid:
    return fuse_into_one(_with_both_sides(single_solid(_floor_body_inner().fuse(_floor_body_outer()))))


def floor_bib() -> Solid:
    plan = [(XF + 425, 0), (XF + 425, 100), (XF + 1075, 300), (XF + 1200, 300), (XF + 1200, 0)]
    return fuse_into_one(_with_both_sides(prism_along_z(plan, 0, 50)))


def floor_foot() -> tuple[Solid, Solid]:
    plan = [(XF + 650, 650), (XF + 650, 890), (XF + 825, 890), (XF + 1350, 760), (XF + 1350, 625)]
    half = prism_along_z(plan, 50, 100)
    return half, mirrored(half)


def floor_sidewall() -> tuple[Solid, Solid]:
    plan = [(XR - 335, 400), (XR - 150, 365), (XR + 350, 365), (XR + 350, 345), (XR - 335, 345)]
    side = [(XR - 335, 35), (XR + 350, 35), (XR + 350, 250), (XR + 300, 250), (XR - 335, 175 + 75 * 15 / 650)]
    half = single_solid(prism_along_z(plan, 35, 275) & prism_along_y(side, 340, 410))
    return half, mirrored(half)


def floor_board() -> tuple[Solid, Solid]:
    plan = [
        (XF + 650, 890),
        (XF + 825, 890),
        (XF + 1350, 750),
        (XF + 1350, 710),
        (XF + 750, 800),
        (XF + 650, 800),
    ]
    below_trim = [(XF + 650, 70), (XF + 1350, 70), (XF + 1350, 200), (XF + 912.5, 450), (XF + 650, 450)]
    half = single_solid(prism_along_z(plan, 70, 450) & prism_along_y(below_trim, 700, 900))
    return half, mirrored(half)


def floor_fence() -> tuple[Solid, Solid]:
    half = box((XR - 315, XR + 135), (170, 310), (25, 225))
    return half, mirrored(half)


def floor_height_envelope() -> tuple[Solid, ...]:
    return (floor_body(), floor_bib(), *floor_foot(), *floor_sidewall(), *floor_fence())


def floor_volumes() -> tuple[Solid, ...]:
    return (*floor_height_envelope(), *floor_board())


def _floor_body_inner() -> Solid:
    plan = [
        (XF + 350, 0),
        (XF + 350, 25),
        (XF + 1250, 340),
        (XF + 1400, 390),
        (XR - 1050, 390),
        (XR - 775, 350),
        (XR - 625, 300),
        (XR - 475, 240),
        (XR + 300, 75),
        (XR + 300, 0),
    ]
    side = [
        (XF + 425, 0),
        (XR + 300, 0),
        (XR + 300, 250),
        (XR - 350, 175),
        (XR - 600, 75),
        (XF + 1450, 75),
        (XF + 1450, 275),
        (XF + 350, 275),
    ]
    outboard_wedge = prism_along_x([(250, 0), (400, 0), (400, 12)], XF, XR + 400)
    trimmed = prism_along_z(plan, 0, 275) & prism_along_y(side, 0, 400)
    return single_solid(single_solid(trimmed) - outboard_wedge)


def _floor_body_outer() -> Solid:
    plan = [
        (XF + 1100, 0),
        (XF + 1100, 770),
        (XR - 335, 700),
        (XR - 335, 400),
        (XR - 150, 365),
        (XR + 300, 365),
        (XR + 300, 0),
    ]
    side = [
        (XF + 1100, 50),
        (XR + 300, 50),
        (XR + 300, 250),
        (XR - 350, 175),
        (XR - 600, 75),
        (XF + 1775, 75),
        (XF + 1100, 175),
    ]
    above_edge = [(350, 175), (650, 125), (770, 75), (800, 75), (800, 300), (350, 300)]
    corner_notch = [(XR - 600, 550), (XR - 335, 400), (XR - 335, 760), (XR - 600, 760)]
    diffuser_cut = [(XR - 525, 50), (XR + 300, 165), (XR + 300, 50)]
    trimmed = single_solid(prism_along_z(plan, 50, 250) & prism_along_y(side, 0, 800))
    cuts = (
        prism_along_x(above_edge, XF + 930, XF + 1775),
        prism_along_z(corner_notch, 75, 250),
        prism_along_y(diffuser_cut, 0, 345),
        box((XR - 325, XR + 300), (345, 400), (50, 100)),
    )
    return single_solid(trimmed.cut(*cuts))


def _with_both_sides(half: Solid) -> list[Solid]:
    return [half, mirrored(half)]
