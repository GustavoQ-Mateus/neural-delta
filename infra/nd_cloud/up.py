import json
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from nd_cloud.pricing import (
    INSTANCE_TYPE,
    SCALING_EFFICIENCY,
    VOLUME_GB,
    Estimate,
    expected_hours,
    instance_cores,
    on_demand_price,
    spot_prices,
)
from nd_cloud.shell import AwsCall, Completed, identify_account

VARIABLES_FILE = "run.auto.tfvars.json"
CONFIRMATION = "yes"
NO_CAPACITY_MARKERS = ("InsufficientInstanceCapacity", "capacity-not-available", "SpotMaxPriceTooLow")
QUOTA_MARKERS = ("MaxSpotInstanceCountExceeded", "VcpuLimitExceeded")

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
    maximum_hours: int


@dataclass(frozen=True, slots=True)
class Operator:
    aws: AwsCall
    terraform: Terraform
    ask: Ask
    infra_directory: Path

    def confirms(self, question: str) -> bool:
        return self.ask(f"{question} Type '{CONFIRMATION}' to continue: ").strip() == CONFIRMATION


def bring_up(options: UpOptions, operator: Operator) -> int:
    account, line = identify_account(operator.aws)
    print(line)
    if not operator.confirms("Is this the account that must pay for this run?"):
        return _stop()
    cores = instance_cores(operator.aws)
    print(f"{INSTANCE_TYPE}: {cores} cores, one MPI process per core")
    prices = spot_prices(operator.aws, datetime.now(UTC))
    for zone, price in prices.items():
        print(f"spot {INSTANCE_TYPE} in {zone}: US$ {price:.4f} per hour")
    zone = options.zone or min(prices, key=lambda name: prices[name])
    if zone not in prices:
        print(f"{INSTANCE_TYPE} has no spot price in {zone}")
        return 1
    purchase = "on-demand" if options.on_demand else "spot"
    price = on_demand_price(operator.aws) if options.on_demand else prices[zone]
    if not _approve(options, operator, cores, purchase, zone, price):
        return _stop()
    initialised = operator.terraform(
        "init", "-input=false", "-reconfigure", f"-backend-config=bucket=neural-delta-tfstate-{account}"
    )
    if initialised.code != 0:
        return initialised.code
    outcome = _apply(options, operator, purchase, zone)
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
    if not _approve(options, operator, cores, "on-demand", zone, on_demand_price(operator.aws)):
        return _stop()
    return _apply(options, operator, "on-demand", zone).code


def _approve(options: UpOptions, operator: Operator, cores: int, purchase: str, zone: str, price: float) -> bool:
    hours = options.hours or expected_hours([mesh for _, mesh in options.jobs], cores)
    estimate = Estimate(hours, price, options.maximum_hours)
    print()
    print(f"purchase: {purchase} in {zone}, US$ {price:.4f} per hour")
    print(f"runs: {', '.join(f'{mode}/{mesh}' for mode, mesh in options.jobs)}")
    print(f"estimated duration: {estimate.hours:.2f} h, estimated cost: US$ {estimate.total_usd:.2f}")
    print(
        f"the duration assumes {SCALING_EFFICIENCY:.0%} parallel efficiency on {cores} cores, "
        "a hypothesis not yet measured"
    )
    print(f"the instance shuts down after {options.maximum_hours} h, ceiling: US$ {estimate.ceiling_usd:.2f}")
    print()
    return operator.confirms("Apply this plan?")


def _apply(options: UpOptions, operator: Operator, purchase: str, zone: str) -> Completed:
    variables = {
        "purchase_option": purchase,
        "instance_type": INSTANCE_TYPE,
        "availability_zone": zone,
        "geometry_dir": options.geometry_directory.resolve().as_posix(),
        "jobs": [{"mode": mode, "mesh": mesh} for mode, mesh in options.jobs],
        "git_commit": options.git_commit,
        "max_runtime_hours": options.maximum_hours,
        "volume_size_gb": VOLUME_GB,
    }
    (operator.infra_directory / VARIABLES_FILE).write_text(json.dumps(variables, indent=2) + "\n", encoding="utf-8")
    return operator.terraform("apply")


def _stop() -> int:
    print("Nothing was applied.")
    return 1
