from datetime import UTC, datetime
from typing import Any

import pytest

from nd_cloud.pricing import (
    MEASURED_CORES,
    MEASURED_MESHING_SECONDS,
    MEASURED_SECONDS_PER_ITERATION,
    MESH_ITERATIONS,
    SCALING_EFFICIENCY,
    SECONDS_PER_HOUR,
    Estimate,
    expected_hours,
    instance_cores,
    job_hours,
    spot_prices,
)


def test_estimate_adds_address_and_disk_to_the_instance_hour() -> None:
    estimate = Estimate(hours=2.0, instance_usd_per_hour=0.5, maximum_hours=8)

    assert estimate.total_usd == pytest.approx(2.0 * (0.5 + 0.005 + 0.08 * 100 / 730))
    assert estimate.ceiling_usd == pytest.approx(4 * estimate.total_usd)


def test_more_runs_take_longer() -> None:
    assert expected_hours(["standard", "fine"], cores=64) > expected_hours(["standard"], cores=64)


def test_standard_on_the_measured_cores_reproduces_the_measurement_without_the_efficiency_loss() -> None:
    measured_hours = (MEASURED_SECONDS_PER_ITERATION * MESH_ITERATIONS["standard"] + MEASURED_MESHING_SECONDS) / (
        SECONDS_PER_HOUR
    )

    assert job_hours("standard", MEASURED_CORES) * SCALING_EFFICIENCY == pytest.approx(measured_hours)


def test_more_cores_shorten_a_run() -> None:
    assert job_hours("standard", cores=64) < job_hours("standard", cores=32)


def test_fine_mesh_takes_about_twice_as_long_as_standard() -> None:
    assert job_hours("fine", cores=64) / job_hours("standard", cores=64) == pytest.approx(1.953, rel=0.01)


def test_instance_cores_come_from_the_instance_type_description() -> None:
    def aws(*_: str) -> Any:
        return {"InstanceTypes": [{"VCpuInfo": {"DefaultCores": 64}}]}

    assert instance_cores(aws) == 64


def test_newest_spot_price_of_each_zone_wins() -> None:
    history = [
        {"AvailabilityZone": "us-east-1a", "Timestamp": "2026-12-08T09:00:00Z", "SpotPrice": "0.70"},
        {"AvailabilityZone": "us-east-1a", "Timestamp": "2026-12-08T10:00:00Z", "SpotPrice": "0.55"},
    ]

    def aws(*_: str) -> Any:
        return {"SpotPriceHistory": history}

    prices = spot_prices(aws, datetime(2026, 12, 8, 10, tzinfo=UTC))

    assert prices == {"us-east-1a": 0.55}
