from typing import Any

import pytest

from nd_cloud import results

ACCOUNT = "111111111111"
CALLER = f"arn:aws:sts::{ACCOUNT}:assumed-role/neural-delta-operator/session"


def test_status_names_the_account_that_was_queried(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(results, "terraform_outputs", lambda: {"bucket": "bucket", "instance_id": "i-1"})
    responses: dict[str, Any] = {
        "get-caller-identity": {"Account": ACCOUNT, "Arn": CALLER},
        "describe-instances": {"Reservations": []},
        "list-objects-v2": {},
    }

    def aws(_: str, operation: str, *__: str) -> Any:
        return responses[operation]

    code = results.show_status(aws)

    output = capsys.readouterr().out
    assert code == 0
    assert output.startswith("AWS account ********1111 as role neural-delta-operator")
    assert "instance i-1: gone" in output
