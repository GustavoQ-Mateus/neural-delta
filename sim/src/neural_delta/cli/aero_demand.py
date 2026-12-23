import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from neural_delta.aero.demand import (
    ASSUMED_TYRE_AND_FUEL_MASS,
    CORNER_MINIMUM_LATERAL_ACCELERATION,
    CORNER_MINIMUM_LENGTH_METERS,
    CURVATURE_SMOOTHING_METERS,
    LINE_STEP_METERS,
    MINIMUM_CAR_MASS_WITHOUT_TYRES,
    REFERENCE_DOWNFORCE_AREA,
    STANDARD_GRAVITY,
    AeroDemand,
    aero_demand,
    dry_air_density,
)
from neural_delta.aero.force_model import AeroCoefficients, AeroForceModel
from neural_delta.aero.mode import AeroMode
from neural_delta.platform.experiments import NO_SEED, ExperimentRecord, RunKind, experiment_run
from neural_delta.telemetry.reference_lap import (
    KELVIN_AT_ZERO_CELSIUS,
    PASCALS_PER_MILLIBAR,
    ReferenceLap,
)
from neural_delta.telemetry.timed_lap import KMH_PER_METER_PER_SECOND

AERO_DEMAND_EXPERIMENT_NAME = "aero-demand"
REPORT_ARTIFACT_NAME = "aero_demand.txt"
SCENE_SHA256_TAG = "nd.aero.scene_sha256"
CAR_MASS = MINIMUM_CAR_MASS_WITHOUT_TYRES + ASSUMED_TYRE_AND_FUEL_MASS
WATTS_PER_KILOWATT = 1000.0


class SceneFileError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"aerodynamic scene refused: {reason}")
        self.reason = reason


class _Part(BaseModel):
    model_config = ConfigDict(frozen=True, extra="ignore", allow_inf_nan=False)


class _Mode(_Part):
    lift_coefficient: float
    drag_coefficient: float


class _Reference(_Part):
    reference_area: Annotated[float, Field(gt=0)]


class _Provenance(_Part):
    geometry_version: str
    regulation_edition: str


class _Scene(_Part):
    provenance: _Provenance
    reference: _Reference
    modes: dict[AeroMode, _Mode]


@dataclass(frozen=True, slots=True)
class CarAerodynamics:
    force_model: AeroForceModel
    geometry_version: str
    regulation_edition: str
    scene_sha256: str


def read_scene(path: Path, air_density: float) -> CarAerodynamics:
    try:
        content = path.read_bytes()
    except FileNotFoundError:
        raise SceneFileError(f"there is no {path.name}, it is written by neural-delta aero scene") from None
    try:
        scene = _Scene.model_validate_json(content)
    except ValidationError as error:
        fields = ", ".join(".".join(str(part) for part in detail["loc"]) for detail in error.errors()[:3])
        raise SceneFileError(f"{path.name} is not a scene, see {fields}") from None
    missing = [mode.value for mode in AeroMode if mode not in scene.modes]
    if missing:
        raise SceneFileError(f"{path.name} has no {', '.join(missing)}")
    corner, straight = (
        AeroCoefficients(
            lift_coefficient=scene.modes[mode].lift_coefficient,
            drag_coefficient=scene.modes[mode].drag_coefficient,
        )
        for mode in (AeroMode.CORNER_MODE, AeroMode.STRAIGHT_MODE)
    )
    return CarAerodynamics(
        force_model=AeroForceModel(
            reference_area=scene.reference.reference_area,
            air_density=air_density,
            corner_mode=corner,
            straight_mode=straight,
        ),
        geometry_version=scene.provenance.geometry_version,
        regulation_edition=scene.provenance.regulation_edition,
        scene_sha256=hashlib.sha256(content).hexdigest(),
    )


def demand_of(lap: ReferenceLap, car: CarAerodynamics) -> AeroDemand:
    return aero_demand(
        lap.track,
        lap.minimum_curvature_line,
        measured_distance=lap.measured.distance,
        measured_speed=lap.measured.speed,
        gap_distances=lap.gap_distances,
        force_model=car.force_model,
        mass=CAR_MASS,
        reference_downforce_area=REFERENCE_DOWNFORCE_AREA,
    )


def air_density_of(lap: ReferenceLap) -> float:
    return dry_air_density(lap.air_pressure, lap.air_temperature)


def report_text(demand: AeroDemand, lap: ReferenceLap, car: CarAerodynamics) -> str:
    model = car.force_model
    downforce_area = -model.corner_mode.lift_coefficient * model.reference_area
    pressure = lap.air_pressure / PASCALS_PER_MILLIBAR
    temperature = lap.air_temperature - KELVIN_AT_ZERO_CELSIUS
    smaller_window, larger_window = demand.other_smoothing_windows
    lines = [
        "Aerodynamic demand of the real lap, a diagnosis that neither approves nor rejects the car",
        "",
        "Assumptions",
        f"- Lap: {lap.lap_time} s on {lap.compound} tyres, {lap.session}. Fuel, engine mode and slipstream unknown.",
        f"- Mass: {CAR_MASS:.0f} kg, {MINIMUM_CAR_MASS_WITHOUT_TYRES:.0f} kg from article C4.1 of the regulation and "
        f"{ASSUMED_TYRE_AND_FUEL_MASS:.0f} kg supposed for tyres and fuel.",
        f"- Air: {model.air_density:.4f} kg/m3, dry air at {pressure:.1f} mbar and {temperature:.1f} C, "
        "medians of the session.",
        f"- Car: geometry {car.geometry_version}, reference area {model.reference_area} m2, "
        f"corner mode CL.A {downforce_area:.3f} m2 in corners, straight mode on the straight.",
        f"- Reference car: CL.A {REFERENCE_DOWNFORCE_AREA} m2, Katz (2006).",
        "- Curvature of the calculated minimum curvature line, not of the line of the driver, "
        f"with a moving average of {demand.smoothing_window:.0f} m.",
        "- A corner is a stretch of the line, on one side, with lateral acceleration of at least "
        f"{CORNER_MINIMUM_LATERAL_ACCELERATION / STANDARD_GRAVITY:g} g for at least "
        f"{CORNER_MINIMUM_LENGTH_METERS:.0f} m. The numbers are not the official ones of the circuit.",
        "- Only the lateral demand on a flat track: braking, traction, banking and relief are left out.",
        "- mu is the friction the tyre would need. The peak of each corner is an upper side estimate, "
        "because the calculated line is not the line of the driver. The value at the slowest point is beside it.",
        "",
        "Corners (distances in meters from the finish line)",
        "  #  from    to     at  speed km/h  radius m  lat g  downforce N     mu  ref N  ref mu  "
        f"mu {smaller_window:.0f} m  mu {larger_window:.0f} m  slowest km/h  slow mu  slow ref  gap",
    ]
    for number, corner in enumerate(demand.corners, start=1):
        smaller, larger = corner.friction_by_smoothing
        lines.append(
            f"{number:>3} {corner.start:>5.0f} {corner.end:>5.0f} {corner.distance:>6.0f} "
            f"{corner.speed * KMH_PER_METER_PER_SECOND:>11.0f} {corner.radius:>9.0f} "
            f"{corner.lateral_acceleration / STANDARD_GRAVITY:>6.2f} {corner.downforce:>12.0f} "
            f"{corner.required_friction:>6.2f} {corner.reference_downforce:>6.0f} "
            f"{corner.reference_required_friction:>7.2f} {smaller:>8.2f} {larger:>8.2f} "
            f"{corner.slowest_speed * KMH_PER_METER_PER_SECOND:>13.0f} {corner.slowest_required_friction:>8.2f} "
            f"{corner.slowest_reference_required_friction:>9.2f}  {'yes' if corner.interpolated else ''}".rstrip()
        )
    straight = demand.straight
    lines += [
        f"Highest mu of the line outside these corners: {demand.highest_friction_outside_corners:.2f}.",
        "",
        "Straight",
        f"- Highest measured speed {straight.speed * KMH_PER_METER_PER_SECOND:.0f} km/h: drag "
        f"{straight.drag:.0f} N, drag power {straight.power / WATTS_PER_KILOWATT:.0f} kW.",
        "",
    ]
    return "\n".join(lines)


def record_demand(
    *,
    tracking_uri: str,
    data_dir: Path,
    demand: AeroDemand,
    text: str,
    lap: ReferenceLap,
    car: CarAerodynamics,
    git_commit: str | None,
    git_dirty: bool | None,
    manifest_sha256: str,
    environment: Mapping[str, str],
) -> str:
    model = car.force_model
    record = ExperimentRecord(
        seed=NO_SEED,
        hyperparameters={
            "mass_kg": CAR_MASS,
            "mass_from_regulation_kg": MINIMUM_CAR_MASS_WITHOUT_TYRES,
            "mass_supposed_for_tyres_and_fuel_kg": ASSUMED_TYRE_AND_FUEL_MASS,
            "air_density": model.air_density,
            "reference_area": model.reference_area,
            "lift_coefficient_corner_mode": model.corner_mode.lift_coefficient,
            "drag_coefficient_straight_mode": model.straight_mode.drag_coefficient,
            "reference_downforce_area": REFERENCE_DOWNFORCE_AREA,
            "curvature_smoothing_m": CURVATURE_SMOOTHING_METERS,
            "corner_minimum_lateral_acceleration": CORNER_MINIMUM_LATERAL_ACCELERATION,
            "corner_minimum_length_m": CORNER_MINIMUM_LENGTH_METERS,
            "line_step_m": LINE_STEP_METERS,
        },
        git_commit=git_commit,
        git_dirty=git_dirty,
        data_manifest_sha256=manifest_sha256,
        environment=environment,
        regulation_edition=car.regulation_edition,
        geometry_version=car.geometry_version,
        kind=RunKind.ANALYSIS,
        extra_tags={SCENE_SHA256_TAG: car.scene_sha256},
    )
    with experiment_run(
        tracking_uri=tracking_uri,
        data_dir=data_dir,
        experiment_name=AERO_DEMAND_EXPERIMENT_NAME,
        record=record,
    ) as run:
        for name, value in _metrics(demand).items():
            run.log_metric(name, value)
        run.log_text(REPORT_ARTIFACT_NAME, text)
    return run.run_id


def _metrics(demand: AeroDemand) -> dict[str, float]:
    metrics: dict[str, float] = {
        "corner_count": float(len(demand.corners)),
        "straight_speed_ms": demand.straight.speed,
        "straight_drag_power_kw": demand.straight.power / WATTS_PER_KILOWATT,
        "required_friction_max_outside_corners": demand.highest_friction_outside_corners,
    }
    if demand.corners:
        metrics["required_friction_max"] = max(corner.required_friction for corner in demand.corners)
        metrics["reference_required_friction_max"] = max(
            corner.reference_required_friction for corner in demand.corners
        )
    for number, corner in enumerate(demand.corners, start=1):
        metrics[f"corner_{number:02d}_required_friction"] = corner.required_friction
        metrics[f"corner_{number:02d}_speed_ms"] = corner.speed
    return metrics
