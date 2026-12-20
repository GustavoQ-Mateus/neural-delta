import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from nd_cloud.pricing import DEFAULT_SPOT_MAXIMUM_HOURS, INSTANCE_TYPE, VOLUME_GB
from nd_cloud.shell import Completed
from nd_cloud.up import VARIABLES_FILE, Operator, UpOptions, bring_up

SPOT_HISTORY = {
    "SpotPriceHistory": [
        {"AvailabilityZone": "us-east-1a", "Timestamp": "2026-12-08T10:00:00Z", "SpotPrice": "0.60"},
        {"AvailabilityZone": "us-east-1b", "Timestamp": "2026-12-08T10:00:00Z", "SpotPrice": "0.52"},
    ]
}
ON_DEMAND = {
    "PriceList": [
        json.dumps({"terms": {"OnDemand": {"a": {"priceDimensions": {"b": {"pricePerUnit": {"USD": "1.64"}}}}}}})
    ]
}
NO_CAPACITY = Completed(1, "Error: InsufficientInstanceCapacity: no capacity")
SUCCESS = Completed(0, "")


class FakeCloud:
    def __init__(self, answers: Sequence[str], applies: Sequence[Completed]) -> None:
        self.answers = list(answers)
        self.applies = list(applies)
        self.terraform_calls: list[tuple[str, ...]] = []
        self.purchases: list[str] = []
        self.infra_directory = Path()

    def aws(self, service: str, operation: str, *_: str) -> Any:
        responses: dict[str, Any] = {
            "get-caller-identity": {
                "Account": "111111111111",
                "Arn": "arn:aws:sts::111111111111:assumed-role/neural-delta-operator/test",
            },
            "describe-spot-price-history": SPOT_HISTORY,
            "get-products": ON_DEMAND,
            "describe-availability-zones": {
                "AvailabilityZones": [{"ZoneName": "us-east-1a"}, {"ZoneName": "us-east-1c"}]
            },
            "describe-instance-types": {"InstanceTypes": [{"VCpuInfo": {"DefaultCores": 64}}]},
        }
        return responses[operation]

    def terraform(self, *arguments: str) -> Completed:
        self.terraform_calls.append(arguments)
        if arguments[0] != "apply":
            return SUCCESS
        variables = json.loads((self.infra_directory / VARIABLES_FILE).read_text(encoding="utf-8"))
        self.purchases.append(variables["purchase_option"])
        return self.applies.pop(0)

    def ask(self, _: str) -> str:
        return self.answers.pop(0)

    def run(
        self,
        directory: Path,
        jobs: list[tuple[str, str]] | None = None,
        on_demand: bool = False,
        maximum_hours: int | None = None,
        zone: str | None = None,
    ) -> int:
        self.infra_directory = directory
        options = UpOptions(
            geometry_directory=directory,
            jobs=jobs or [("CORNER_MODE", "standard")],
            git_commit="",
            on_demand=on_demand,
            zone=zone,
            hours=None,
            maximum_hours=maximum_hours,
        )
        return bring_up(options, Operator(self.aws, self.terraform, self.ask, directory))


@pytest.mark.parametrize("answers", [["no"], ["yes", "no"], ["yes", ""]])
def test_nothing_is_applied_without_both_confirmations(tmp_path: Path, answers: list[str]) -> None:
    cloud = FakeCloud(answers, applies=[])

    code = cloud.run(tmp_path)

    assert code == 1
    assert cloud.terraform_calls == []


def test_confirmed_run_applies_spot_in_the_cheapest_zone_after_showing_the_cost(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[SUCCESS])

    code = cloud.run(tmp_path)

    variables = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))
    assert code == 0
    assert variables["availability_zone"] == "us-east-1b"
    assert variables["volume_size_gb"] == VOLUME_GB
    assert variables["instance_type"] == INSTANCE_TYPE
    assert cloud.purchases == ["spot"]
    output = capsys.readouterr().out
    assert "estimated cost: US$" in output
    assert "64 cores" in output
    assert "s per iteration" in output
    assert "assuming time proportional to the cells" in output


def test_missing_spot_capacity_offers_on_demand_only_with_a_new_confirmation(tmp_path: Path) -> None:
    cloud = FakeCloud(["yes", "yes", "yes"], applies=[NO_CAPACITY, SUCCESS])

    code = cloud.run(tmp_path)

    assert code == 0
    assert cloud.purchases == ["spot", "on-demand"]


def test_refusing_the_on_demand_offer_applies_nothing_else(tmp_path: Path) -> None:
    cloud = FakeCloud(["yes", "yes", "no"], applies=[NO_CAPACITY])

    code = cloud.run(tmp_path)

    assert code == 1
    assert cloud.purchases == ["spot"]


def test_other_apply_errors_do_not_offer_on_demand(tmp_path: Path) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[Completed(1, "Error: AccessDenied")])

    code = cloud.run(tmp_path)

    assert code == 1
    assert cloud.purchases == ["spot"]


def test_spot_keeps_the_default_ceiling_of_eight_hours(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[SUCCESS])
    plan = [("CORNER_MODE", "standard"), ("STRAIGHT_MODE", "standard"), ("CORNER_MODE", "fine")]

    code = cloud.run(tmp_path, jobs=plan)

    variables = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))
    assert code == 0
    assert variables["max_runtime_hours"] == DEFAULT_SPOT_MAXIMUM_HOURS
    assert len(variables["jobs"]) == 3
    assert "runs: CORNER_MODE/standard, STRAIGHT_MODE/standard, CORNER_MODE/fine" in capsys.readouterr().out


def test_on_demand_for_several_runs_is_refused_with_one_command_per_run(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cloud = FakeCloud([], applies=[])
    plan = [("CORNER_MODE", "standard"), ("STRAIGHT_MODE", "standard")]

    code = cloud.run(tmp_path, jobs=plan, on_demand=True)

    output = capsys.readouterr().out
    assert code == 1
    assert cloud.terraform_calls == []
    assert "--on-demand --job CORNER_MODE:standard" in output
    assert "--on-demand --job STRAIGHT_MODE:standard" in output


def test_on_demand_for_one_run_gets_a_ceiling_computed_for_that_run(tmp_path: Path) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[SUCCESS])

    code = cloud.run(tmp_path, on_demand=True)

    variables = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))
    assert code == 0
    assert variables["purchase_option"] == "on-demand"
    assert variables["max_runtime_hours"] < DEFAULT_SPOT_MAXIMUM_HOURS


def test_missing_spot_capacity_for_several_runs_does_not_offer_on_demand(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[NO_CAPACITY])
    plan = [("CORNER_MODE", "standard"), ("STRAIGHT_MODE", "standard")]

    code = cloud.run(tmp_path, jobs=plan)

    output = capsys.readouterr().out
    assert code == 1
    assert cloud.purchases == ["spot"]
    assert "--on-demand --job STRAIGHT_MODE:standard" in output


def test_an_explicit_ceiling_can_lower_but_not_raise_the_on_demand_ceiling(tmp_path: Path) -> None:
    lowered = FakeCloud(["yes", "yes"], applies=[SUCCESS])
    raised = FakeCloud(["yes", "yes"], applies=[SUCCESS])

    lowered.run(tmp_path, on_demand=True, maximum_hours=1)
    low = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))["max_runtime_hours"]
    raised.run(tmp_path, on_demand=True, maximum_hours=12)
    high = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))["max_runtime_hours"]

    assert low == 1
    assert high < 12


def test_on_demand_in_a_zone_without_spot_price_is_applied(tmp_path: Path) -> None:
    cloud = FakeCloud(["yes", "yes"], applies=[SUCCESS])

    code = cloud.run(tmp_path, on_demand=True, zone="us-east-1c")

    variables = json.loads((tmp_path / VARIABLES_FILE).read_text(encoding="utf-8"))
    assert code == 0
    assert variables["availability_zone"] == "us-east-1c"


@pytest.mark.parametrize(("on_demand", "zone"), [(True, "eu-west-1a"), (False, "us-east-1c")])
def test_unusable_zone_applies_nothing(tmp_path: Path, on_demand: bool, zone: str) -> None:
    cloud = FakeCloud(["yes"], applies=[])

    code = cloud.run(tmp_path, on_demand=on_demand, zone=zone)

    assert code == 1
    assert cloud.terraform_calls == []
