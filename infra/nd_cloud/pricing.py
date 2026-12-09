import json
from dataclasses import dataclass
from datetime import datetime
from typing import Any

from nd_cloud.shell import REGION, AwsCall, CommandError

INSTANCE_TYPE = "c7a.8xlarge"
PUBLIC_IPV4_USD_PER_HOUR = 0.005
GP3_USD_PER_GB_MONTH = 0.08
VOLUME_GB = 100
HOURS_PER_MONTH = 730
SETUP_HOURS = 0.25
HOURS_PER_JOB = {"coarse": 0.1, "standard": 1.5, "fine": 3.0}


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
        extras = PUBLIC_IPV4_USD_PER_HOUR + GP3_USD_PER_GB_MONTH * VOLUME_GB / HOURS_PER_MONTH
        return hours * (self.instance_usd_per_hour + extras)


def expected_hours(meshes: list[str]) -> float:
    return SETUP_HOURS + sum(HOURS_PER_JOB[mesh] for mesh in meshes)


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
