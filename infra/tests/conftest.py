import pytest

from nd_cloud.shell import EXPECTED_ACCOUNT_VARIABLE

TEST_ACCOUNT = "111111111111"


@pytest.fixture(autouse=True)
def expected_account(monkeypatch: pytest.MonkeyPatch) -> str:
    monkeypatch.setenv(EXPECTED_ACCOUNT_VARIABLE, TEST_ACCOUNT)
    return TEST_ACCOUNT
