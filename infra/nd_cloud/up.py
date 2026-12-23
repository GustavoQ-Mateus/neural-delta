import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from nd_cloud.pricing import (
    DEFAULT_SPOT_MAXIMUM_HOURS,
    INSTANCE_TYPE,
    MEASURED_CORES,
    MEASURED_SECONDS_PER_ITERATION,
    REGION,
    VOLUME_GB,
    Estimate,
    expected_hours,
    instance_cores,
    on_demand_maximum_hours,
    on_demand_price,
    spot_prices,
)
from nd_cloud.shell import AwsCall, Completed, require_operator

VARIABLES_FILE = "run.auto.tfvars.json"
CONFIRMATION = "yes"
NO_CAPACITY_MARKERS = ("InsufficientInstanceCapacity", "capacity-not-available", "SpotMaxPriceTooLow")
QUOTA_MARKERS = ("MaxSpotInstanceCountExceeded", "VcpuLimitExceeded")
MAXIMUM_RUNTIME_HOURS = 12

Ask = Callable[[str], str]
Terraform = Callable[..., Completed]


@dataclass(frozen=True, slots=True)
class UpOptions:
    geometry_directory: Path
    jobs: list[tuple[str, str]]
    git_commit: str
    on_demand: bool
    zone: str | None
    hours: float | None
    maximum_hours: int | None


@dataclass(frozen=True, slots=True)
class Plan:
    purchase: str
    zone: str
    price: float
    runs: str
    estimate: Estimate


@dataclass(frozen=True, slots=True)
class Operator:
    aws: AwsCall
    terraform: Terraform
    ask: Ask
    infra_directory: Path

    def confirms(self, question: str) -> bool:
        return self.ask(f"{question} Type '{CONFIRMATION}' to continue: ").strip() == CONFIRMATION


def bring_up(options: UpOptions, operator: Operator) -> int:
    if options.on_demand and len(options.jobs) != 1:
        return _split_on_demand(options)
    account, line = require_operator(operator.aws)
    print(line)
    if not operator.confirms("Is this the account that must pay for this run?"):
        return _stop()
    cores = instance_cores(operator.aws)
    print(f"{INSTANCE_TYPE}: {cores} cores, one MPI process per core")
    if options.on_demand and options.zone:
        if options.zone not in _region_zones(operator.aws):
            print(f"{options.zone} is not an availability zone of {REGION}")
            return 1
        zone, price = options.zone, on_demand_price(operator.aws)
    else:
        prices = spot_prices(operator.aws, datetime.now(UTC))
        for name, spot_price in prices.items():
            print(f"spot {INSTANCE_TYPE} in {name}: US$ {spot_price:.4f} per hour")
        zone = options.zone or min(prices, key=lambda name: prices[name])
        if zone not in prices:
            print(f"{INSTANCE_TYPE} has no spot price in {zone}")
            return 1
        price = on_demand_price(operator.aws) if options.on_demand else prices[zone]
    purchase = "on-demand" if options.on_demand else "spot"
    plan = _plan(options, cores, purchase, zone, price)
    if not _approve(operator, plan, cores):
        return _stop()
    initialised = operator.terraform(
        "init", "-input=false", "-reconfigure", f"-backend-config=bucket=neural-delta-tfstate-{account}"
    )
    if initialised.code != 0:
        return initialised.code
    outcome = _apply(options, operator, plan)
    if outcome.code == 0:
        return 0
    if any(marker in outcome.errors for marker in QUOTA_MARKERS):
        print(
            f"The account quota is below the {cores} vCPUs of {INSTANCE_TYPE} for this purchase option, "
            "see the runbook."
        )
        return outcome.code
    if purchase != "spot" or not any(marker in outcome.errors for marker in NO_CAPACITY_MARKERS):
        return outcome.code
    print(f"There is no spot capacity in {zone}. ADR 0011 allows the same instance on demand.")
    if len(options.jobs) != 1:
        _split_on_demand(options)
        return outcome.code
    fallback = _plan(options, cores, "on-demand", zone, on_demand_price(operator.aws))
    if not _approve(operator, fallback, cores):
        return _stop()
    return _apply(options, operator, fallback).code


def tear_down(aws: AwsCall, terraform: Terraform) -> int:
    print(require_operator(aws)[1])
    return terraform("destroy").code


def _region_zones(aws: AwsCall) -> set[str]:
    response = aws("ec2", "describe-availability-zones")
    return {str(entry["ZoneName"]) for entry in response["AvailabilityZones"]}


def _plan(options: UpOptions, cores: int, purchase: str, zone: str, price: float) -> Plan:
    hours = options.hours or expected_hours([mesh for _, mesh in options.jobs], cores)
    if purchase == "spot":
        maximum = options.maximum_hours or DEFAULT_SPOT_MAXIMUM_HOURS
    else:
        maximum = min(options.maximum_hours or MAXIMUM_RUNTIME_HOURS, on_demand_maximum_hours(hours, price))
    runs = ", ".join(f"{mode}/{mesh}" for mode, mesh in options.jobs)
    return Plan(purchase, zone, price, runs, Estimate(hours, price, maximum))


def _split_on_demand(options: UpOptions) -> int:
    print("On demand runs one execution per up, so that no confirmation shows more than about US$ 10.")
    print("Run these one at a time, and do not destroy between them, so that a stopped run resumes:")
    for mode, mesh in options.jobs:
        print(f"  up --geometry-dir {options.geometry_directory} --on-demand --job {mode}:{mesh}")
    return 1


def _approve(operator: Operator, plan: Plan, cores: int) -> bool:
    estimate = plan.estimate
    print()
    print(f"purchase: {plan.purchase} in {plan.zone}, US$ {plan.price:.4f} per hour")
    print(f"runs: {plan.runs}")
    print(f"estimated duration: {estimate.hours:.2f} h, estimated cost: US$ {estimate.total_usd:.2f}")
    print(
        f"the duration scales the standard mesh measured on {MEASURED_CORES} cores ({MEASURED_SECONDS_PER_ITERATION} s "
        f"per iteration) to {cores} cores, assuming time proportional to the cells and inversely to the cores"
    )
    print(f"the instance shuts down after {estimate.maximum_hours} h, ceiling: US$ {estimate.ceiling_usd:.2f}")
    if estimate.hours > estimate.maximum_hours:
        print("the estimate is longer than the ceiling: if the instance stops, run the same up again to resume")
    print()
    return operator.confirms("Apply this plan?")


def _apply(options: UpOptions, operator: Operator, plan: Plan) -> Completed:
    variables = {
        "purchase_option": plan.purchase,
        "instance_type": INSTANCE_TYPE,
        "availability_zone": plan.zone,
        "geometry_dir": options.geometry_directory.resolve().as_posix(),
        "jobs": [{"mode": mode, "mesh": mesh} for mode, mesh in options.jobs],
        "git_commit": options.git_commit,
        "max_runtime_hours": plan.estimate.maximum_hours,
        "volume_size_gb": VOLUME_GB,
    }
    (operator.infra_directory / VARIABLES_FILE).write_text(json.dumps(variables, indent=2) + "\n", encoding="utf-8")
    return operator.terraform("apply")


def _stop() -> int:
    print("Nothing was applied.")
    return 1
