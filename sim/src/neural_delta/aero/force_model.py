from dataclasses import dataclass

from neural_delta.aero.mode import MAXIMUM_MODE_TRANSITION_SECONDS, AeroMode


class InvalidAeroValueError(ValueError):
    pass


@dataclass(frozen=True, slots=True)
class AeroCoefficients:
    lift_coefficient: float
    drag_coefficient: float


@dataclass(frozen=True, slots=True)
class AeroForceModel:
    reference_area: float
    air_density: float
    corner_mode: AeroCoefficients
    straight_mode: AeroCoefficients

    def __post_init__(self) -> None:
        if self.reference_area <= 0 or self.air_density <= 0:
            raise InvalidAeroValueError("reference area and air density must be positive")

    def dynamic_pressure(self, speed: float) -> float:
        if speed < 0:
            raise InvalidAeroValueError("speed cannot be negative")
        return 0.5 * self.air_density * speed**2

    def coefficients(
        self,
        mode: AeroMode,
        seconds_since_switch: float = MAXIMUM_MODE_TRANSITION_SECONDS,
    ) -> AeroCoefficients:
        if seconds_since_switch < 0:
            raise InvalidAeroValueError("time since the mode switch cannot be negative")
        previous, target = self.straight_mode, self.corner_mode
        if mode is AeroMode.STRAIGHT_MODE:
            previous, target = target, previous
        if seconds_since_switch >= MAXIMUM_MODE_TRANSITION_SECONDS:
            return target
        progress = seconds_since_switch / MAXIMUM_MODE_TRANSITION_SECONDS
        return AeroCoefficients(
            lift_coefficient=_between(previous.lift_coefficient, target.lift_coefficient, progress),
            drag_coefficient=_between(previous.drag_coefficient, target.drag_coefficient, progress),
        )

    def downforce(
        self,
        speed: float,
        mode: AeroMode,
        seconds_since_switch: float = MAXIMUM_MODE_TRANSITION_SECONDS,
    ) -> float:
        coefficient = self.coefficients(mode, seconds_since_switch).lift_coefficient
        return -coefficient * self.dynamic_pressure(speed) * self.reference_area

    def drag(
        self,
        speed: float,
        mode: AeroMode,
        seconds_since_switch: float = MAXIMUM_MODE_TRANSITION_SECONDS,
    ) -> float:
        coefficient = self.coefficients(mode, seconds_since_switch).drag_coefficient
        return coefficient * self.dynamic_pressure(speed) * self.reference_area


def _between(start: float, end: float, progress: float) -> float:
    return start + (end - start) * progress
