import json
import tarfile
from pathlib import Path

import pytest

from nd_cfd import checkpoint, configuration, run, settings
from nd_cfd.geometry import load_geometry
from nd_cfd.parameters import Job
from nd_cfd.run import ResumeError, execute
from nd_cfd.state import RunState, save_state


def test_checkpoint_of_another_mode_is_not_resumed(geometry_file: Path, tmp_path: Path) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    work = tmp_path / "work"
    previous = tmp_path / "previous"
    previous.mkdir()
    state = RunState(geometry.version, "STRAIGHT_MODE", "coarse", 4, geometry.stl_sha256, "", "")
    save_state(previous, state)
    configuration.mark_checkpoint(work / "checkpoint", "")
    checkpoint.archive_mesh(previous, work / "checkpoint")
    job = Job("CORNER_MODE", settings.MESH_LEVELS["coarse"], cores=4, iterations=300, checkpoint_seconds=600)

    with pytest.raises(ResumeError):
        execute(geometry, job, work)


class Recorder:
    def __init__(self, checkpoints: Path) -> None:
        self.checkpoints = checkpoints
        self.calls: list[str] = []
        self.mesh_present_when_prepared: bool | None = None

    def prepare(self, geometry: object, job: Job, case: Path, checkpoints: Path) -> RunState:
        self.calls.append("prepare")
        self.mesh_present_when_prepared = (checkpoints / checkpoint.MESH_ARCHIVE).exists()
        return RunState("", job.mode, job.mesh.name, job.cores, "", "", "")

    def resume(self, geometry: object, job: Job, case: Path, checkpoints: Path) -> tuple[RunState, int]:
        self.calls.append("resume")
        return RunState("", job.mode, job.mesh.name, job.cores, "", "", ""), 100

    def solve(self, *_: object) -> None:
        self.calls.append("solve")

    def write_result(self, case: Path, results: Path, geometry: object, job: Job, *_: object) -> Path:
        self.calls.append("write_result")
        return results / "result.tar.gz"


@pytest.fixture
def recorder(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Recorder:
    recorded = Recorder(tmp_path / "work" / "checkpoint")
    monkeypatch.setattr(run, "_prepare", recorded.prepare)
    monkeypatch.setattr(run, "_resume", recorded.resume)
    monkeypatch.setattr(run, "_solve", recorded.solve)
    monkeypatch.setattr(run, "write_result", recorded.write_result)
    return recorded


def make_job(case_configuration: str) -> Job:
    return Job(
        "CORNER_MODE",
        settings.MESH_LEVELS["coarse"],
        cores=4,
        iterations=300,
        checkpoint_seconds=600,
        case_configuration=case_configuration,
    )


def make_checkpoint(checkpoints: Path, case_configuration: str, tmp_path: Path) -> None:
    case = tmp_path / "case"
    case.mkdir()
    (case / "marker").write_text("mesh", encoding="utf-8")
    checkpoint.archive_mesh(case, checkpoints)
    configuration.mark_checkpoint(checkpoints, case_configuration)


def make_result(results: Path, case_configuration: str) -> None:
    results.mkdir(parents=True)
    meta = results / "case-meta.json"
    meta.write_text(json.dumps({"case_configuration": case_configuration}), encoding="utf-8")
    with tarfile.open(results / "result.tar.gz", "w:gz") as archive:
        archive.add(meta, arcname="case-meta.json")
    meta.unlink()


def test_checkpoint_of_the_same_configuration_is_resumed(
    geometry_file: Path, tmp_path: Path, recorder: Recorder
) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    make_checkpoint(tmp_path / "work" / "checkpoint", "key-a", tmp_path)

    execute(geometry, make_job("key-a"), tmp_path / "work")

    assert recorder.calls == ["resume", "solve", "write_result"]


def test_checkpoint_of_another_configuration_is_ignored_and_discarded_before_the_mesh_is_rebuilt(
    geometry_file: Path, tmp_path: Path, recorder: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    make_checkpoint(tmp_path / "work" / "checkpoint", "key-a", tmp_path)

    execute(geometry, make_job("key-b"), tmp_path / "work")

    assert recorder.calls == ["prepare", "solve", "write_result"]
    assert recorder.mesh_present_when_prepared is False
    assert "ignoring the checkpoint of another case configuration" in capsys.readouterr().out


def test_checkpoint_without_a_configuration_marker_is_ignored(
    geometry_file: Path, tmp_path: Path, recorder: Recorder
) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    make_checkpoint(tmp_path / "work" / "checkpoint", "key-a", tmp_path)
    (tmp_path / "work" / "checkpoint" / configuration.CHECKPOINT_MARKER).unlink()

    execute(geometry, make_job("key-a"), tmp_path / "work")

    assert recorder.calls == ["prepare", "solve", "write_result"]


def test_result_of_the_same_configuration_is_kept_and_nothing_runs(
    geometry_file: Path, tmp_path: Path, recorder: Recorder
) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    make_result(tmp_path / "work" / "result", "key-a")

    path = execute(geometry, make_job("key-a"), tmp_path / "work")

    assert path == tmp_path / "work" / "result" / "result.tar.gz"
    assert recorder.calls == []


def test_result_of_another_configuration_is_ignored_and_the_case_runs_again(
    geometry_file: Path, tmp_path: Path, recorder: Recorder, capsys: pytest.CaptureFixture[str]
) -> None:
    geometry = load_geometry(geometry_file, "CORNER_MODE")
    make_result(tmp_path / "work" / "result", "key-a")

    execute(geometry, make_job("key-b"), tmp_path / "work")

    assert recorder.calls == ["prepare", "solve", "write_result"]
    assert not (tmp_path / "work" / "result" / "result.tar.gz").exists()
    assert "ignoring the result of another case configuration" in capsys.readouterr().out
