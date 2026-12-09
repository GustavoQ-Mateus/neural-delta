import json
import math
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from nd_cloud.shell import REGION, AwsCall, CommandError

INSTANCE_TYPE = "c7a.16xlarge"
PUBLIC_IPV4_USD_PER_HOUR = 0.005
GP3_USD_PER_GB_MONTH = 0.08
VOLUME_GB = 100
HOURS_PER_MONTH = 730
SETUP_HOURS = 0.25
SECONDS_PER_HOUR = 3600
DEFAULT_SPOT_MAXIMUM_HOURS = 8
ON_DEMAND_CEILING_FACTOR = 1.5
ON_DEMAND_CONFIRMATION_LIMIT_USD = 10.0

MEASURED_CORES = 6
MEASURED_STANDARD_CELLS = 3_756_404
MEASURED_SECONDS_PER_ITERATION = 14.7
MEASURED_MESHING_SECONDS = 1021
STANDARD_BASE_CELL = 0.8
FINE_BASE_CELL = 0.64
SCALING_EFFICIENCY = 0.6

MESH_CELLS = {
    "coarse": 190_000,
    "standard": MEASURED_STANDARD_CELLS,
    "fine": round(MEASURED_STANDARD_CELLS * (STANDARD_BASE_CELL / FINE_BASE_CELL) ** 3),
}
MESH_ITERATIONS = {"coarse": 300, "standard": 2000, "fine": 2000}
SOLVER_CORE_SECONDS_PER_CELL_ITERATION = MEASURED_SECONDS_PER_ITERATION * MEASURED_CORES / MEASURED_STANDARD_CELLS
MESHING_CORE_SECONDS_PER_CELL = MEASURED_MESHING_SECONDS * MEASURED_CORES / MEASURED_STANDARD_CELLS


@dataclass(frozen=True, slots=True)
class Estimate:
    hours: float
    instance_usd_per_hour: float
    maximum_hours: float

    @property
    def total_usd(self) -> float:
        return self._cost(self.hours)

    @property
    def ceiling_usd(self) -> float:
        return self._cost(self.maximum_hours)

    def _cost(self, hours: float) -> float:
        return hours * hourly_usd(self.instance_usd_per_hour)


def hourly_usd(instance_usd_per_hour: float) -> float:
    extras = PUBLIC_IPV4_USD_PER_HOUR + GP3_USD_PER_GB_MONTH * VOLUME_GB / HOURS_PER_MONTH
    return instance_usd_per_hour + extras


def on_demand_maximum_hours(estimated_hours: float, instance_usd_per_hour: float) -> int:
    by_estimate = math.ceil(estimated_hours * ON_DEMAND_CEILING_FACTOR)
    by_confirmation_limit = math.floor(ON_DEMAND_CONFIRMATION_LIMIT_USD / hourly_usd(instance_usd_per_hour))
    return max(1, min(by_estimate, by_confirmation_limit))


def job_hours(mesh: str, cores: int) -> float:
    core_seconds_per_cell = (
        SOLVER_CORE_SECONDS_PER_CELL_ITERATION * MESH_ITERATIONS[mesh] + MESHING_CORE_SECONDS_PER_CELL
    )
    return MESH_CELLS[mesh] * core_seconds_per_cell / (cores * SCALING_EFFICIENCY) / SECONDS_PER_HOUR


def expected_hours(meshes: list[str], cores: int) -> float:
    return SETUP_HOURS + sum(job_hours(mesh, cores) for mesh in meshes)


def instance_cores(aws: AwsCall) -> int:
    response = aws("ec2", "describe-instance-types", "--instance-types", INSTANCE_TYPE)
    types = response["InstanceTypes"]
    if not types:
        raise CommandError(f"{INSTANCE_TYPE} is not offered in {REGION}")
    return int(types[0]["VCpuInfo"]["DefaultCores"])


def spot_prices(aws: AwsCall, now: datetime) -> dict[str, float]:
    response = aws(
        "ec2",
        "describe-spot-price-history",
        "--instance-types",
        INSTANCE_TYPE,
        "--product-descriptions",
        "Linux/UNIX",
        "--start-time",
        now.strftime("%Y-%m-%dT%H:%M:%SZ"),
    )
    latest: dict[str, tuple[str, float]] = {}
    for entry in response["SpotPriceHistory"]:
        zone, moment = str(entry["AvailabilityZone"]), str(entry["Timestamp"])
        if zone not in latest or moment > latest[zone][0]:
            latest[zone] = (moment, float(entry["SpotPrice"]))
    if not latest:
        raise CommandError(f"no spot price for {INSTANCE_TYPE} in {REGION}")
    return {zone: price for zone, (_, price) in sorted(latest.items())}


def on_demand_price(aws: AwsCall) -> float:
    fields = {
        "instanceType": INSTANCE_TYPE,
        "regionCode": REGION,
        "operatingSystem": "Linux",
        "tenancy": "Shared",
        "preInstalledSw": "NA",
        "capacitystatus": "Used",
    }
    filters = [f"Type=TERM_MATCH,Field={field},Value={value}" for field, value in fields.items()]
    response = aws("pricing", "get-products", "--service-code", "AmazonEC2", "--filters", *filters)
    for product in response["PriceList"]:
        document: Any = json.loads(product)
        for term in document["terms"]["OnDemand"].values():
            for dimension in term["priceDimensions"].values():
                price = float(dimension["pricePerUnit"]["USD"])
                if price > 0:
                    return price
    raise CommandError(f"no on demand price for {INSTANCE_TYPE} in {REGION}")
