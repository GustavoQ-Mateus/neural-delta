import subprocess
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

INFRA = Path(__file__).resolve().parents[1]
TERRAFORM_TEST_TIMEOUT_SECONDS = 300


def test_spot_plan_omits_the_shutdown_behavior_and_on_demand_plan_terminates() -> None:
    completed = subprocess.run(
        ["terraform", f"-chdir={INFRA}", "test", "-no-color", "-filter=tests/shutdown_behavior.tftest.hcl"],
        capture_output=True,
        text=True,
        timeout=TERRAFORM_TEST_TIMEOUT_SECONDS,
        check=False,
    )

    assert completed.returncode == 0, completed.stdout + completed.stderr
