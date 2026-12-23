from typing import Any

import pytest

from nd_cloud.shell import EXPECTED_ACCOUNT_VARIABLE, CommandError, Completed, mask_account, require_operator
from nd_cloud.up import tear_down

ACCOUNT = "111111111111"
OPERATOR = f"arn:aws:sts::{ACCOUNT}:assumed-role/neural-delta-operator/session"


def _caller(account: str, arn: str) -> Any:
    def aws(_: str, operation: str, *__: str) -> Any:
        assert operation == "get-caller-identity"
        return {"Account": account, "Arn": arn}

    return aws


def test_operator_role_of_the_expected_account_is_accepted() -> None:
    account, line = require_operator(_caller(ACCOUNT, OPERATOR))

    assert account == ACCOUNT
    assert line == "AWS account ********1111 as role neural-delta-operator"


@pytest.mark.parametrize(
    ("account", "arn", "reason"),
    [
        (ACCOUNT, f"arn:aws:iam::{ACCOUNT}:root", "root user is refused"),
        ("222222222222", "arn:aws:sts::222222222222:assumed-role/neural-delta-operator/session", "not to"),
        (ACCOUNT, f"arn:aws:iam::{ACCOUNT}:user/author", "use the project profile"),
        (ACCOUNT, f"arn:aws:sts::{ACCOUNT}:assumed-role/other-operator/session", "use the project profile"),
    ],
)
def test_other_identities_are_refused(account: str, arn: str, reason: str) -> None:
    with pytest.raises(CommandError, match=reason):
        require_operator(_caller(account, arn))


@pytest.mark.parametrize("value", ["", "12345", "not-an-account"])
def test_missing_or_invalid_expected_account_is_refused(monkeypatch: pytest.MonkeyPatch, value: str) -> None:
    monkeypatch.setenv(EXPECTED_ACCOUNT_VARIABLE, value)

    with pytest.raises(CommandError, match=EXPECTED_ACCOUNT_VARIABLE):
        require_operator(_caller(ACCOUNT, OPERATOR))


def test_refusal_never_prints_the_full_account() -> None:
    with pytest.raises(CommandError) as refused:
        require_operator(_caller("222222222222", "arn:aws:sts::222222222222:assumed-role/x/y"))

    assert "222222222222" not in str(refused.value)
    assert ACCOUNT not in str(refused.value)


def test_mask_keeps_only_the_last_digits() -> None:
    assert mask_account(ACCOUNT) == "********1111"


def test_destroy_does_not_run_terraform_for_root() -> None:
    calls: list[tuple[str, ...]] = []

    def terraform(*arguments: str) -> Completed:
        calls.append(arguments)
        return Completed(0, "")

    with pytest.raises(CommandError):
        tear_down(_caller(ACCOUNT, f"arn:aws:iam::{ACCOUNT}:root"), terraform)

    assert calls == []


def test_destroy_runs_terraform_for_the_operator() -> None:
    calls: list[tuple[str, ...]] = []

    def terraform(*arguments: str) -> Completed:
        calls.append(arguments)
        return Completed(0, "")

    code = tear_down(_caller(ACCOUNT, OPERATOR), terraform)

    assert code == 0
    assert calls == [("destroy",)]
