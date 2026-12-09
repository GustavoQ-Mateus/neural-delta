import json
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REGION = "us-east-1"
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


def identify_account(aws_call: AwsCall) -> tuple[str, str]:
    identity = aws_call("sts", "get-caller-identity")
    return str(identity["Account"]), f"AWS account {identity['Account']} as {identity['Arn']}"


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
