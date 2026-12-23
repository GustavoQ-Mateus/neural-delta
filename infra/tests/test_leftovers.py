from typing import Any

import pytest

from nd_cloud.leftovers import find_leftovers, report_leftovers

ACCOUNT = "111111111111"
CALLER = f"arn:aws:sts::{ACCOUNT}:assumed-role/neural-delta-operator/session"


def _cloud(**overrides: Any) -> Any:
    responses: dict[str, Any] = {
        "get-caller-identity": {"Account": ACCOUNT, "Arn": CALLER},
        "describe-instances": {"Reservations": []},
        "describe-volumes": {"Volumes": []},
        "describe-spot-instance-requests": {"SpotInstanceRequests": []},
        "describe-security-groups": {"SecurityGroups": []},
        "list-buckets": {"Buckets": [{"Name": f"neural-delta-tfstate-{ACCOUNT}"}, {"Name": "unrelated"}]},
        "list-roles": {"Roles": [{"RoleName": "other-project"}, {"RoleName": "neural-delta-operator"}]},
        "list-instance-profiles": {"InstanceProfiles": []},
        "describe-budgets": {"Budgets": [{"BudgetName": "neural-delta-monthly"}]},
        "get-resources": {"ResourceTagMappingList": [{"ResourceARN": "arn:aws:s3:::neural-delta-tfstate"}]},
    }
    responses.update({name.replace("_", "-"): value for name, value in overrides.items()})

    def aws(_: str, operation: str, *__: str) -> Any:
        return responses[operation]

    return aws


def test_state_bucket_and_budget_are_accepted() -> None:
    assert find_leftovers(_cloud(), ACCOUNT) == []


def test_any_other_project_resource_is_reported() -> None:
    aws = _cloud(
        describe_instances={"Reservations": [{"Instances": [{"InstanceId": "i-1"}]}]},
        list_buckets={"Buckets": [{"Name": f"neural-delta-cfd-{ACCOUNT}"}]},
        list_roles={"Roles": [{"RoleName": "neural-delta-cfd-runner"}]},
        get_resources={"ResourceTagMappingList": [{"ResourceARN": "arn:aws:sqs:us-east-1:1:queue"}]},
    )

    found = find_leftovers(aws, ACCOUNT)

    assert found == [
        "instance i-1",
        f"bucket neural-delta-cfd-{ACCOUNT}",
        "role neural-delta-cfd-runner",
        "tagged resource arn:aws:sqs:us-east-1:1:queue",
    ]


def test_report_names_the_account_that_was_checked(capsys: pytest.CaptureFixture[str]) -> None:
    code = report_leftovers(_cloud())

    output = capsys.readouterr().out
    assert code == 0
    assert "AWS account ********1111 as role neural-delta-operator" in output


@pytest.mark.parametrize(("tagged_project", "expected"), [("neural-delta", ["spot request sir-1"]), ("other", [])])
def test_only_spot_requests_of_the_project_are_reported(tagged_project: str, expected: list[str]) -> None:
    cloud = _cloud()

    def aws(service: str, operation: str, *arguments: str) -> Any:
        if operation != "describe-spot-instance-requests":
            return cloud(service, operation, *arguments)
        tag_filter = f"Name=tag:project,Values={tagged_project}"
        filtered_out = any(item.startswith("Name=tag:") and item != tag_filter for item in arguments)
        return {"SpotInstanceRequests": [] if filtered_out else [{"SpotInstanceRequestId": "sir-1"}]}

    assert find_leftovers(aws, ACCOUNT) == expected
