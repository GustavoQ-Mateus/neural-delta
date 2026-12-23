import json
import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REGION = "us-east-1"
OPERATOR_ROLE = "neural-delta-operator"
EXPECTED_ACCOUNT_VARIABLE = "ND_AWS_ACCOUNT_ID"
ACCOUNT_PATTERN = re.compile(r"\d{12}")
VISIBLE_ACCOUNT_DIGITS = 4
INFRA_DIRECTORY = Path(__file__).resolve().parent.parent
REPOSITORY = INFRA_DIRECTORY.parent

AwsCall = Callable[..., Any]


class CommandError(Exception):
    pass


@dataclass(frozen=True, slots=True)
class Completed:
    code: int
    errors: str


def aws(*arguments: str) -> Any:
    output = capture([_tool("aws"), *arguments, "--region", REGION, "--output", "json"])
    return json.loads(output) if output.strip() else {}


def require_operator(aws_call: AwsCall) -> tuple[str, str]:
    expected = os.environ.get(EXPECTED_ACCOUNT_VARIABLE, "").strip()
    if not ACCOUNT_PATTERN.fullmatch(expected):
        raise CommandError(
            f"set {EXPECTED_ACCOUNT_VARIABLE} to the 12 digit account of the project, see docs/operacao/cfd-na-aws.md"
        )
    identity = aws_call("sts", "get-caller-identity")
    account, arn = str(identity["Account"]), str(identity["Arn"])
    if arn.endswith(":root"):
        raise CommandError(f"the root user is refused, use the project profile that assumes {OPERATOR_ROLE}")
    if account != expected:
        raise CommandError(f"the session belongs to account {mask_account(account)}, not to {mask_account(expected)}")
    if f":assumed-role/{OPERATOR_ROLE}/" not in arn:
        raise CommandError(f"use the project profile, which assumes the {OPERATOR_ROLE} role")
    return account, f"AWS account {mask_account(account)} as role {OPERATOR_ROLE}"


def mask_account(account: str) -> str:
    return "*" * max(len(account) - VISIBLE_ACCOUNT_DIGITS, 0) + account[-VISIBLE_ACCOUNT_DIGITS:]


def capture(command: list[str], cwd: Path | None = None) -> str:
    completed = subprocess.run(command, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if completed.returncode != 0:
        raise CommandError(completed.stderr.strip() or f"{command[0]} ended with code {completed.returncode}")
    return completed.stdout


def terraform(*arguments: str) -> Completed:
    command = [_tool("terraform"), f"-chdir={INFRA_DIRECTORY}", *arguments]
    errors: list[str] = []
    with subprocess.Popen(command, stderr=subprocess.PIPE, text=True, encoding="utf-8", errors="replace") as process:
        for line in process.stderr or []:
            sys.stderr.write(line)
            errors.append(line)
    return Completed(process.returncode, "".join(errors))


def terraform_outputs() -> dict[str, str]:
    document: Any = json.loads(capture([_tool("terraform"), f"-chdir={INFRA_DIRECTORY}", "output", "-json"]))
    if not document:
        raise CommandError("the stack has no outputs, run 'up' first")
    return {name: str(entry["value"]) for name, entry in document.items()}


def aws_copy(*arguments: str) -> str:
    return capture([_tool("aws"), "s3", *arguments, "--region", REGION])


def _tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        raise CommandError(f"{name} was not found in PATH")
    return path
