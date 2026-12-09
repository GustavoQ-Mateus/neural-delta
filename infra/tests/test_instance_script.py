import shutil
import subprocess
import sys
from pathlib import Path

import pytest

pytestmark = pytest.mark.integration

REPOSITORY = Path(__file__).resolve().parents[2]
HOST = Path(__file__).resolve().parent / "host"
TEMPLATE = REPOSITORY / "infra" / "templates" / "run-jobs.sh.tftpl"
GENERATOR = REPOSITORY / "cfd" / "test_body" / "generate.py"
IMAGE = "neural-delta-cfd"
BUCKET = "fake-bucket"
JOB_KEY = "test-body/CORNER_MODE/coarse"
INSTANCE = "i-local-test"
MAX_RUNTIME_MINUTES = 480
FINAL_UPLOAD_MINUTES = 15
SOLVER_SECONDS = 20
RUN_TIMEOUT_SECONDS = 1200


class HostRun:
    def __init__(self, completed: subprocess.CompletedProcess[str], store: Path) -> None:
        self.completed = completed
        self.store = store

    @property
    def keys(self) -> set[str]:
        root = self.store / BUCKET
        return {path.relative_to(root).as_posix() for path in root.rglob("*") if path.is_file()}

    @property
    def shutdown_calls(self) -> list[str]:
        return (self.store / "_calls" / "shutdown").read_text(encoding="utf-8").splitlines()

    def read(self, key: str) -> str:
        return (self.store / BUCKET / key).read_text(encoding="utf-8", errors="replace")

    def assert_stopped_and_reported(self) -> None:
        assert self.completed.returncode != 0
        assert not [key for key in self.keys if key.startswith("results/")]
        assert f"logs/{INSTANCE}/nd-run.log" in self.keys
        assert "finished with status" in self.read(f"logs/{INSTANCE}/nd-run.log")
        assert self.shutdown_calls[0] == f"-h +{MAX_RUNTIME_MINUTES}"
        assert f"-h +{FINAL_UPLOAD_MINUTES}" in self.shutdown_calls
        assert self.shutdown_calls[-1] == "-h now"


@pytest.fixture(scope="module", autouse=True)
def image_is_available() -> None:
    inspected = subprocess.run(["docker", "image", "inspect", IMAGE], capture_output=True, check=False)
    if inspected.returncode != 0:
        pytest.skip(f"the {IMAGE} image is not built")


def render_script() -> str:
    values = {
        "bucket": BUCKET,
        "region": "us-east-1",
        "geometry_version": "test-body",
        "jobs": "CORNER_MODE/coarse",
        "git_commit": "0" * 40,
        "cores": 4,
        "checkpoint_seconds": 60,
        "max_runtime_minutes": MAX_RUNTIME_MINUTES,
        "final_upload_minutes": FINAL_UPLOAD_MINUTES,
    }
    text = TEMPLATE.read_text(encoding="utf-8")
    for name, value in values.items():
        text = text.replace("${" + name + "}", str(value))
    assert "${" not in text
    return text


def prepare_host(directory: Path) -> Path:
    host = directory / "host"
    shutil.copytree(HOST, host)
    for path in host.rglob("*"):
        if path.is_file():
            path.write_bytes(path.read_bytes().replace(b"\r\n", b"\n"))
    (host / "run-jobs.sh").write_text(render_script(), encoding="utf-8", newline="\n")
    return host


def run_host(directory: Path, environment: dict[str, str], corrupt_stl: bool = False) -> HostRun:
    store = directory / "s3"
    inputs = store / BUCKET / "inputs"
    subprocess.run([sys.executable, str(GENERATOR), str(inputs)], check=True, capture_output=True)
    if corrupt_stl:
        with (inputs / "CORNER_MODE.stl").open("a", encoding="utf-8") as stl:
            stl.write(" ")
    host = prepare_host(directory)
    command = ["docker", "run", "--rm", "--user", "root", "--network", "none", "--shm-size=1g", "--entrypoint", "bash"]
    command += ["-v", f"{store}:/s3", "-v", f"{host}:/host:ro"]
    for name, value in environment.items():
        command += ["-e", f"{name}={value}"]
    command += [IMAGE, "/host/host.sh"]
    completed = subprocess.run(
        command, capture_output=True, text=True, check=False, timeout=RUN_TIMEOUT_SECONDS, encoding="utf-8"
    )
    return HostRun(completed, store)


def test_successful_run_uploads_the_result_and_shuts_down(tmp_path: Path) -> None:
    run = run_host(tmp_path, {})

    assert run.completed.returncode == 0
    assert f"results/{JOB_KEY}/result.tar.gz" in run.keys
    assert f"logs/{JOB_KEY}/log.simpleFoam" in run.keys
    assert "Mesh OK." in run.read(f"logs/{JOB_KEY}/log.checkMesh")
    assert "memory used MiB" in run.read(f"logs/{INSTANCE}/nd-run.log")
    assert run.shutdown_calls[-1] == "-h now"


def test_checkmesh_failure_ships_the_log_and_shuts_down_before_the_solver(tmp_path: Path) -> None:
    run = run_host(tmp_path, {"ND_TEST_FAIL_CHECKMESH": "1"})

    run.assert_stopped_and_reported()
    assert "Failed 1 mesh checks." in run.read(f"logs/{JOB_KEY}/log.checkMesh")
    assert f"logs/{JOB_KEY}/log.simpleFoam" not in run.keys
    assert not [key for key in run.keys if key.startswith("checkpoints/")]
    assert "finished with status 1" in run.read(f"logs/{INSTANCE}/nd-run.log")


def test_solver_crash_keeps_the_mesh_checkpoint_and_the_solver_log_and_shuts_down(tmp_path: Path) -> None:
    run = run_host(tmp_path, {"ND_TEST_SOLVER_SECONDS": str(SOLVER_SECONDS)})

    run.assert_stopped_and_reported()
    assert f"logs/{JOB_KEY}/log.simpleFoam" in run.keys
    assert f"checkpoints/{JOB_KEY}/mesh.tar" in run.keys
    assert "Mesh OK." in run.read(f"logs/{JOB_KEY}/log.checkMesh")


def test_input_with_a_wrong_hash_stops_before_any_meshing_and_shuts_down(tmp_path: Path) -> None:
    run = run_host(tmp_path, {}, corrupt_stl=True)

    run.assert_stopped_and_reported()
    assert f"logs/{JOB_KEY}/log.blockMesh" not in run.keys
