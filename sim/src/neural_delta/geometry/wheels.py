from dataclasses import dataclass
from enum import StrEnum

from build123d import Axis, Face, Solid, Wire

from neural_delta.geometry import design, regulation
from neural_delta.geometry.solids import box, single_solid

SHOULDER_DEPTH = 8.0
SIDEWALL_TOP_BELOW_TREAD = 32.0
SIDEWALL_BOTTOM_ABOVE_LIP = 14.0
ROTATION_AXIS = (0.0, -1.0, 0.0)


class WheelName(StrEnum):
    FRONT_LEFT = "wheel_front_left"
    FRONT_RIGHT = "wheel_front_right"
    REAR_LEFT = "wheel_rear_left"
    REAR_RIGHT = "wheel_rear_right"


@dataclass(frozen=True, slots=True)
class WheelDimensions:
    axle_x: float
    origin_y: float
    rim_width: float
    tyre_diameter: float
    tread_width: float

    @property
    def tyre_radius(self) -> float:
        return self.tyre_diameter / 2

    @property
    def center_y(self) -> float:
        return self.origin_y + self.rim_width / 2

    @property
    def center_z(self) -> float:
        return design.GROUND_HEIGHT + self.tyre_radius - design.TYRE_DEFLECTION


FRONT_WHEEL = WheelDimensions(
    axle_x=design.FRONT_AXLE_X,
    origin_y=design.FRONT_WHEEL_ORIGIN_Y,
    rim_width=regulation.FRONT_RIM_OVERALL_WIDTH,
    tyre_diameter=design.FRONT_TYRE_DIAMETER,
    tread_width=design.FRONT_TYRE_TREAD_WIDTH,
)
REAR_WHEEL = WheelDimensions(
    axle_x=design.REAR_AXLE_X,
    origin_y=design.REAR_WHEEL_ORIGIN_Y,
    rim_width=regulation.REAR_RIM_OVERALL_WIDTH,
    tyre_diameter=design.REAR_TYRE_DIAMETER,
    tread_width=design.REAR_TYRE_TREAD_WIDTH,
)


def wheel_dimensions(name: WheelName) -> WheelDimensions:
    return FRONT_WHEEL if name in (WheelName.FRONT_LEFT, WheelName.FRONT_RIGHT) else REAR_WHEEL


def wheel_center(name: WheelName) -> tuple[float, float, float]:
    dimensions = wheel_dimensions(name)
    side = 1 if name in (WheelName.FRONT_RIGHT, WheelName.REAR_RIGHT) else -1
    return dimensions.axle_x, side * dimensions.center_y, dimensions.center_z


def wheel(name: WheelName) -> Solid:
    dimensions = wheel_dimensions(name)
    center_x, center_y, center_z = wheel_center(name)
    profile = Face(Wire.make_polygon([(radius, offset, 0) for radius, offset in wheel_profile(dimensions)]))
    revolved = Solid.revolve(profile, 360, Axis.Y).translate((center_x, center_y, center_z))
    patch_height = design.GROUND_HEIGHT - design.CONTACT_PATCH_BELOW_GROUND
    reach = dimensions.tyre_diameter
    below_patch = box(
        (center_x - reach, center_x + reach),
        (center_y - reach, center_y + reach),
        (patch_height - reach, patch_height),
    )
    return single_solid(revolved - below_patch)


def wheel_profile(dimensions: WheelDimensions) -> list[tuple[float, float]]:
    rim_half = dimensions.rim_width / 2
    lip_radius = regulation.RIM_LIP_EXTERNAL_DIAMETER / 2
    tread_half = dimensions.tread_width / 2
    radius = dimensions.tyre_radius
    sidewall_half = rim_half + design.TYRE_SIDEWALL_BULGE
    one_side = [
        (0.0, rim_half),
        (lip_radius, rim_half),
        (lip_radius + SIDEWALL_BOTTOM_ABOVE_LIP, sidewall_half),
        (radius - SIDEWALL_TOP_BELOW_TREAD, sidewall_half),
        (radius - SHOULDER_DEPTH, tread_half + SHOULDER_DEPTH),
        (radius, tread_half),
    ]
    return [(r, -offset) for r, offset in one_side] + list(reversed(one_side))
