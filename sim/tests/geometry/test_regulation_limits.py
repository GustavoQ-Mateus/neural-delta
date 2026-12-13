import math
from collections.abc import Sequence

import numpy as np
import pytest
from build123d import Axis, Plane, Solid, Vector
from numpy.typing import NDArray

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry import design, regulation, volumes
from neural_delta.geometry.car import Car
from neural_delta.geometry.mesh import tessellate
from neural_delta.geometry.solids import box
from neural_delta.geometry.wheels import WheelName, wheel_center, wheel_dimensions

VOLUME_TOLERANCE = 1.0
LENGTH_TOLERANCE = 0.01
SAMPLE_SPACING = 25.0
FRONT_WHEELS = (WheelName.FRONT_LEFT, WheelName.FRONT_RIGHT)
REAR_WHEELS = (WheelName.REAR_LEFT, WheelName.REAR_RIGHT)

pytestmark = pytest.mark.parametrize("mode", list(AeroMode))


def volume_outside(parts: Sequence[Solid], envelope: Sequence[Solid]) -> float:
    return sum(solid.volume for part in parts for solid in part.cut(*envelope).solids())


def surface_samples(solid: Solid) -> NDArray[np.float64]:
    samples: list[NDArray[np.float64]] = []
    triangles: list[NDArray[np.float64]] = list(tessellate(solid).corners())
    for triangle in triangles:
        longest = float(np.max(np.linalg.norm(triangle - np.roll(triangle, 1, axis=0), axis=1)))
        steps = max(1, math.ceil(longest / SAMPLE_SPACING))
        weights = [
            (first / steps, second / steps, (steps - first - second) / steps)
            for first in range(steps + 1)
            for second in range(steps + 1 - first)
        ]
        samples.append(np.array(weights) @ triangle)
    return np.concatenate(samples)


def lowest_heights(points: NDArray[np.float64], envelope: Sequence[Solid]) -> NDArray[np.float64]:
    order = np.argsort(points[:, 0])
    ordered = points[order]
    lowest = np.full(len(points), np.inf)
    for solid in envelope:
        triangles: list[NDArray[np.float64]] = list(tessellate(solid).corners())
        for corners in triangles:
            a, b, c = corners
            area = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if abs(area) < LENGTH_TOLERANCE:
                continue
            start = int(np.searchsorted(ordered[:, 0], corners[:, 0].min(), side="left"))
            end = int(np.searchsorted(ordered[:, 0], corners[:, 0].max(), side="right"))
            x, y = ordered[start:end, 0], ordered[start:end, 1]
            second = ((x - a[0]) * (c[1] - a[1]) - (y - a[1]) * (c[0] - a[0])) / area
            third = ((b[0] - a[0]) * (y - a[1]) - (b[1] - a[1]) * (x - a[0])) / area
            covered = (second >= 0) & (third >= 0) & (second + third <= 1)
            height = a[2] + second * (b[2] - a[2]) + third * (c[2] - a[2])
            lowest[start:end] = np.where(covered, np.minimum(lowest[start:end], height), lowest[start:end])
    restored = np.empty_like(lowest)
    restored[order] = lowest
    return restored


def incidence_degrees(element: Solid, at_y: float) -> float:
    slab = box((-2000, 6000), (at_y - 0.5, at_y + 0.5), (-500, 2000))
    (section,) = (element & slab).solids()
    points = tessellate(section).vertices
    leading = points[points[:, 0].argmin()]
    trailing = points[points[:, 0].argmax()]
    return math.degrees(math.atan2(trailing[2] - leading[2], trailing[0] - leading[0]))


def test_c2_1_x_runs_rearwards_y_to_the_right_and_z_upwards(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    car = cars[mode]
    front_wing_center = car.front_wing.elements[0].center()
    rear_wing_center = car.rear_wing.elements[0].center()

    assert front_wing_center.X < rear_wing_center.X
    assert front_wing_center.Z < rear_wing_center.Z
    assert car.wheels[WheelName.FRONT_RIGHT].center().Y > 0 > car.wheels[WheelName.FRONT_LEFT].center().Y
    assert car.wheels[WheelName.REAR_RIGHT].center().Y > 0 > car.wheels[WheelName.REAR_LEFT].center().Y


def test_c2_3_no_part_but_the_wheels_is_further_than_950_mm_from_the_symmetry_plane(
    mode: AeroMode,
    cars: dict[AeroMode, Car],
) -> None:
    bounds = cars[mode].body.bounding_box()

    assert bounds.max.Y <= regulation.MAXIMUM_HALF_WIDTH
    assert bounds.min.Y >= -regulation.MAXIMUM_HALF_WIDTH


def test_c2_3_no_part_lies_below_the_floor_reference_volumes(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    envelope = volumes.floor_height_envelope()
    highest = max(solid.bounding_box().max.Z for solid in envelope)
    points = surface_samples(cars[mode].body)
    points = points[points[:, 2] < highest]

    lowest = lowest_heights(points, envelope)

    below = points[np.isfinite(lowest) & (points[:, 2] < lowest - LENGTH_TOLERANCE)]
    assert len(below) == 0, below[:10]


def test_c2_3_wheelbase_is_at_most_3400_mm(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    wheels = cars[mode].wheels
    front = wheels[WheelName.FRONT_RIGHT].bounding_box().center()
    rear = wheels[WheelName.REAR_RIGHT].bounding_box().center()

    assert rear.X - front.X <= regulation.MAXIMUM_WHEELBASE + LENGTH_TOLERANCE


def test_c2_3_front_axle_is_between_0_and_150_mm_behind_the_survival_cell_front(
    mode: AeroMode,
    cars: dict[AeroMode, Car],
) -> None:
    front = cars[mode].wheels[WheelName.FRONT_RIGHT].bounding_box().center()

    behind = front.X - design.SURVIVAL_CELL_FRONT_X

    assert behind + LENGTH_TOLERANCE >= regulation.MINIMUM_FRONT_AXLE_BEHIND_SURVIVAL_CELL_FRONT
    assert behind - LENGTH_TOLERANCE <= regulation.MAXIMUM_FRONT_AXLE_BEHIND_SURVIVAL_CELL_FRONT


def test_c2_3_cockpit_rear_is_between_1830_and_2030_mm_behind_the_survival_cell_front(
    mode: AeroMode,
    cars: dict[AeroMode, Car],
) -> None:
    body = cars[mode].body
    inside_cockpit = Vector(design.COCKPIT_REAR_X - 20, 0, 600)
    behind_cockpit = Vector(design.COCKPIT_REAR_X + 40, 0, 600)

    distance = design.COCKPIT_REAR_X - design.SURVIVAL_CELL_FRONT_X

    assert not body.is_inside(inside_cockpit)
    assert body.is_inside(behind_cockpit)
    assert distance >= regulation.MINIMUM_COCKPIT_REAR_BEHIND_SURVIVAL_CELL_FRONT
    assert distance <= regulation.MAXIMUM_COCKPIT_REAR_BEHIND_SURVIVAL_CELL_FRONT


def test_c3_10_front_wing_profiles_lie_within_rv_fw_profiles(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    elements = cars[mode].front_wing.elements

    assert volume_outside(elements, [volumes.front_wing_profiles()]) < VOLUME_TOLERANCE


def test_c3_10_front_wing_has_up_to_three_sections_in_a_y_plane(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    slab = box((-2000, 0), (399.5, 400.5), (0, 500))

    sections = sum(len((element & slab).solids()) for element in cars[mode].front_wing.elements)

    assert 0 < sections <= regulation.MAXIMUM_WING_ELEMENTS_PER_SECTION


def test_c3_10_front_wing_slot_gaps_are_between_5_and_15_mm(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    main, first_flap, second_flap = cars[mode].front_wing.elements[:3]
    smallest, largest = regulation.FRONT_WING_SLOT_GAP_RANGE

    if mode is AeroMode.CORNER_MODE:
        assert smallest <= main.distance_to(first_flap) <= largest
        assert smallest <= first_flap.distance_to(second_flap) <= largest


def test_c3_11_rear_wing_profiles_lie_within_rv_rw_profiles(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    elements = cars[mode].rear_wing.elements

    assert volume_outside(elements, [volumes.rear_wing_profiles()]) < VOLUME_TOLERANCE


def test_c3_11_rear_wing_slot_gap_is_between_8_and_12_mm(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    main, flap = cars[mode].rear_wing.elements[:2]
    smallest, largest = regulation.REAR_WING_SLOT_GAP_RANGE

    if mode is AeroMode.CORNER_MODE:
        assert smallest <= main.distance_to(flap) <= largest


def test_c3_5_floor_lies_within_the_floor_reference_volumes(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    assert volume_outside(cars[mode].floor, volumes.floor_volumes()) < VOLUME_TOLERANCE


def test_c3_10_10_and_c3_11_6_straight_mode_only_reduces_flap_incidence(
    mode: AeroMode,
    cars: dict[AeroMode, Car],
) -> None:
    corner = cars[AeroMode.CORNER_MODE]
    car = cars[mode]
    front = design.STRAIGHT_MODE_FRONT_FLAP_REDUCTION_DEGREES
    rear = design.STRAIGHT_MODE_REAR_FLAP_REDUCTION_DEGREES
    flaps = [
        (corner.front_wing.elements[1], car.front_wing.elements[1], 400, front),
        (corner.front_wing.elements[2], car.front_wing.elements[2], 400, front),
        (corner.rear_wing.elements[1], car.rear_wing.elements[1], 0, rear),
    ]

    for corner_flap, flap, at_y, design_reduction in flaps:
        reduction = incidence_degrees(corner_flap, at_y) - incidence_degrees(flap, at_y)

        if mode is AeroMode.CORNER_MODE:
            assert reduction == pytest.approx(0, abs=0.01)
        else:
            assert reduction == pytest.approx(design_reduction, abs=1.0)


def test_c10_7_wheel_rims_have_the_overall_width_and_lip_diameter(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    lip_radius = regulation.RIM_LIP_EXTERNAL_DIAMETER / 2
    for name, wheel in cars[mode].wheels.items():
        center = Vector(*wheel_center(name))
        rim_width = regulation.FRONT_RIM_OVERALL_WIDTH if name in FRONT_WHEELS else regulation.REAR_RIM_OVERALL_WIDTH
        inside_lip = Solid.make_cylinder(lip_radius - 1, 1000, Plane(center - Vector(0, 500, 0), z_dir=(0, 1, 0)))

        rim_bounds = (wheel & inside_lip).solids()[0].bounding_box()
        beyond_face = box(
            (center.X - 600, center.X + 600),
            (center.Y + rim_width / 2 + 0.1, center.Y + rim_width),
            (-200, 900),
        )
        sidewall = (wheel & beyond_face).solids()[0]
        axis = Axis(center, (0, 1, 0))
        closest = min(
            math.hypot(vertex[0] - axis.position.X, vertex[2] - axis.position.Z)
            for vertex in tessellate(sidewall).vertices
        )

        measured_width = rim_bounds.max.Y - rim_bounds.min.Y
        assert measured_width == pytest.approx(rim_width, abs=0.1)
        assert closest == pytest.approx(lip_radius, abs=0.5)


def test_c10_10_wheel_origins_stay_within_the_suspension_width(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    for name, wheel in cars[mode].wheels.items():
        maximum = (
            regulation.MAXIMUM_FRONT_WHEEL_ORIGIN_Y if name in FRONT_WHEELS else regulation.MAXIMUM_REAR_WHEEL_ORIGIN_Y
        )
        center_y = abs(wheel.bounding_box().center().Y)

        assert center_y - wheel_dimensions(name).rim_width / 2 <= maximum + LENGTH_TOLERANCE
