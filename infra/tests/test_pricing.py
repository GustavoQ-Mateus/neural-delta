import importlib.util
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest

from nd_cloud.pricing import (
    MEASURED_CORES,
    MEASURED_MESHING_SECONDS,
    MEASURED_SECONDS_PER_ITERATION,
    MESH_ITERATIONS,
    ON_DEMAND_CONFIRMATION_LIMIT_USD,
    SECONDS_PER_HOUR,
    Estimate,
    expected_hours,
    instance_cores,
    job_hours,
    on_demand_maximum_hours,
    spot_prices,
)


def test_estimate_adds_address_and_disk_to_the_instance_hour() -> None:
    estimate = Estimate(hours=2.0, instance_usd_per_hour=0.5, maximum_hours=8)

    assert estimate.total_usd == pytest.approx(2.0 * (0.5 + 0.005 + 0.08 * 100 / 730))
    assert estimate.ceiling_usd == pytest.approx(4 * estimate.total_usd)


def test_more_runs_take_longer() -> None:
    assert expected_hours(["standard", "fine"], cores=64) > expected_hours(["standard"], cores=64)


def test_standard_on_the_measured_cores_reproduces_the_measurement() -> None:
    measured_hours = (MEASURED_SECONDS_PER_ITERATION * MESH_ITERATIONS["standard"] + MEASURED_MESHING_SECONDS) / (
        SECONDS_PER_HOUR
    )

    assert job_hours("standard", MEASURED_CORES) == pytest.approx(measured_hours)


def test_estimates_stay_coherent_with_the_cost_table_of_the_spec() -> None:
    standard = expected_hours(["standard"], cores=MEASURED_CORES)
    fine = expected_hours(["fine"], cores=MEASURED_CORES)

    assert 1.1 <= standard <= 1.2
    assert 2.0 <= fine <= 2.3


def test_fine_run_fits_the_on_demand_ceiling_so_that_no_warning_is_needed() -> None:
    hours = expected_hours(["fine"], cores=MEASURED_CORES)

    assert hours <= on_demand_maximum_hours(hours, 3.2845)


def test_iterations_of_the_estimator_follow_the_mesh_levels_of_the_case() -> None:
    settings_path = Path(__file__).resolve().parents[2] / "cfd" / "nd_cfd" / "settings.py"
    module_spec = importlib.util.spec_from_file_location("case_settings", settings_path)
    assert module_spec is not None and module_spec.loader is not None
    case_settings = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(case_settings)

    assert {name: level.iterations for name, level in case_settings.MESH_LEVELS.items()} == MESH_ITERATIONS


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


@pytest.mark.parametrize("meshes", [["coarse"], ["standard"], ["fine"]])
def test_on_demand_ceiling_of_one_run_stays_near_the_confirmation_limit(meshes: list[str]) -> None:
    on_demand_price = 3.2845
    hours = expected_hours(meshes, cores=64)

    maximum = on_demand_maximum_hours(hours, on_demand_price)

    assert maximum >= 1
    assert Estimate(hours, on_demand_price, maximum).ceiling_usd <= ON_DEMAND_CONFIRMATION_LIMIT_USD


def test_on_demand_ceiling_follows_the_estimate_when_the_run_is_short() -> None:
    assert on_demand_maximum_hours(0.3, instance_usd_per_hour=0.5) == 1
