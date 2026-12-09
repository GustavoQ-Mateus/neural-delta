from datetime import UTC, datetime
from typing import Any

import pytest

from nd_cloud.pricing import Estimate, expected_hours, spot_prices


def test_estimate_adds_address_and_disk_to_the_instance_hour() -> None:
    estimate = Estimate(hours=2.0, instance_usd_per_hour=0.5, maximum_hours=8)

    assert estimate.total_usd == pytest.approx(2.0 * (0.5 + 0.005 + 0.08 * 100 / 730))
    assert estimate.ceiling_usd == pytest.approx(4 * estimate.total_usd)


def test_more_runs_take_longer() -> None:
    assert expected_hours(["standard", "fine"]) > expected_hours(["standard"])


def test_newest_spot_price_of_each_zone_wins() -> None:
    history = [
        {"AvailabilityZone": "us-east-1a", "Timestamp": "2026-12-08T09:00:00Z", "SpotPrice": "0.70"},
        {"AvailabilityZone": "us-east-1a", "Timestamp": "2026-12-08T10:00:00Z", "SpotPrice": "0.55"},
    ]

    def aws(*_: str) -> Any:
        return {"SpotPriceHistory": history}

    prices = spot_prices(aws, datetime(2026, 12, 8, 10, tzinfo=UTC))

    assert prices == {"us-east-1a": 0.55}
