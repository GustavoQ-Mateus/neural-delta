import subprocess
import time
from collections.abc import Callable
from pathlib import Path

POLL_SECONDS = 5
LOG_TAIL_LINES = 40


class FoamError(Exception):
    pass


def parallel(cores: int, application: str, *arguments: str) -> list[str]:
    return ["mpirun", "--oversubscribe", "-np", str(cores), application, *arguments, "-parallel"]


def run(command: list[str], case: Path, log: Path, on_poll: Callable[[], None] | None = None) -> str:
    log.parent.mkdir(parents=True, exist_ok=True)
    print(f"running {' '.join(command)}", flush=True)
    started = time.monotonic()
    with log.open("w", encoding="utf-8") as output:
        process = subprocess.Popen(command, cwd=case, stdout=output, stderr=subprocess.STDOUT)
        while process.poll() is None:
            try:
                process.wait(timeout=POLL_SECONDS)
            except subprocess.TimeoutExpired:
                if on_poll:
                    on_poll()
    text = log.read_text(encoding="utf-8", errors="replace")
    if process.returncode != 0:
        tail = "\n".join(text.splitlines()[-LOG_TAIL_LINES:])
        raise FoamError(f"{log.name} ended with code {process.returncode}\n{tail}")
    print(f"finished {log.name} in {time.monotonic() - started:.0f} s", flush=True)
    return text
