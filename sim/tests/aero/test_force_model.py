import pytest

from neural_delta.aero.force_model import AeroCoefficients, AeroForceModel, InvalidAeroValueError
from neural_delta.aero.mode import MAXIMUM_MODE_TRANSITION_SECONDS, AeroMode

AIR_DENSITY = 1.225
REFERENCE_AREA = 1.5
CORNER = AeroCoefficients(lift_coefficient=-3.0, drag_coefficient=1.2)
STRAIGHT = AeroCoefficients(lift_coefficient=-2.0, drag_coefficient=0.8)


@pytest.fixture
def model() -> AeroForceModel:
    return AeroForceModel(
        reference_area=REFERENCE_AREA,
        air_density=AIR_DENSITY,
        corner_mode=CORNER,
        straight_mode=STRAIGHT,
    )


def test_dynamic_pressure_is_half_the_density_times_the_speed_squared(model: AeroForceModel) -> None:
    pressure = model.dynamic_pressure(40.0)

    assert pressure == pytest.approx(0.5 * AIR_DENSITY * 40.0**2)


@pytest.mark.parametrize(("mode", "coefficients"), [(AeroMode.CORNER_MODE, CORNER), (AeroMode.STRAIGHT_MODE, STRAIGHT)])
def test_downforce_and_drag_use_the_coefficients_of_the_active_mode(
    model: AeroForceModel,
    mode: AeroMode,
    coefficients: AeroCoefficients,
) -> None:
    downforce = model.downforce(50.0, mode)
    drag = model.drag(50.0, mode)

    force_per_coefficient = 0.5 * AIR_DENSITY * 50.0**2 * REFERENCE_AREA
    assert downforce == pytest.approx(-coefficients.lift_coefficient * force_per_coefficient)
    assert drag == pytest.approx(coefficients.drag_coefficient * force_per_coefficient)


def test_doubling_the_speed_quadruples_both_forces(model: AeroForceModel) -> None:
    slow = (model.downforce(30.0, AeroMode.CORNER_MODE), model.drag(30.0, AeroMode.CORNER_MODE))

    fast = (model.downforce(60.0, AeroMode.CORNER_MODE), model.drag(60.0, AeroMode.CORNER_MODE))

    assert fast == pytest.approx((4 * slow[0], 4 * slow[1]))


def test_a_standing_car_has_no_aerodynamic_force(model: AeroForceModel) -> None:
    forces = (model.downforce(0.0, AeroMode.CORNER_MODE), model.drag(0.0, AeroMode.CORNER_MODE))

    assert forces == (0.0, 0.0)


def test_c3_10_10_and_c3_11_6_a_mode_switch_takes_at_most_400_ms(model: AeroForceModel) -> None:
    coefficients = model.coefficients(AeroMode.STRAIGHT_MODE, seconds_since_switch=0.4)

    assert MAXIMUM_MODE_TRANSITION_SECONDS == 0.4
    assert coefficients == STRAIGHT


@pytest.mark.parametrize(
    ("target", "start", "end"),
    [(AeroMode.STRAIGHT_MODE, CORNER, STRAIGHT), (AeroMode.CORNER_MODE, STRAIGHT, CORNER)],
)
def test_a_switch_moves_the_coefficients_from_the_previous_mode_to_the_target(
    model: AeroForceModel,
    target: AeroMode,
    start: AeroCoefficients,
    end: AeroCoefficients,
) -> None:
    at_start = model.coefficients(target, seconds_since_switch=0.0)
    halfway = model.coefficients(target, seconds_since_switch=MAXIMUM_MODE_TRANSITION_SECONDS / 2)

    assert at_start == start
    assert halfway.lift_coefficient == pytest.approx((start.lift_coefficient + end.lift_coefficient) / 2)
    assert halfway.drag_coefficient == pytest.approx((start.drag_coefficient + end.drag_coefficient) / 2)


def test_forces_during_a_switch_use_the_intermediate_coefficients(model: AeroForceModel) -> None:
    halfway = MAXIMUM_MODE_TRANSITION_SECONDS / 2

    drag = model.drag(50.0, AeroMode.STRAIGHT_MODE, seconds_since_switch=halfway)

    assert drag == pytest.approx(1.0 * 0.5 * AIR_DENSITY * 50.0**2 * REFERENCE_AREA)


@pytest.mark.parametrize(("reference_area", "air_density"), [(0.0, AIR_DENSITY), (REFERENCE_AREA, 0.0)])
def test_a_model_without_area_or_air_is_rejected(reference_area: float, air_density: float) -> None:
    with pytest.raises(InvalidAeroValueError):
        AeroForceModel(reference_area, air_density, CORNER, STRAIGHT)


def test_a_negative_speed_is_rejected(model: AeroForceModel) -> None:
    with pytest.raises(InvalidAeroValueError):
        model.drag(-1.0, AeroMode.CORNER_MODE)


def test_a_negative_time_since_the_switch_is_rejected(model: AeroForceModel) -> None:
    with pytest.raises(InvalidAeroValueError):
        model.coefficients(AeroMode.CORNER_MODE, seconds_since_switch=-0.1)
