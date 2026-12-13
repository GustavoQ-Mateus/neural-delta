from pathlib import Path

from nd_cfd import checkpoint


def _case_with_times(root: Path, *times: int) -> Path:
    case = root / "case"
    for time in times:
        directory = case / "processor0" / str(time)
        directory.mkdir(parents=True)
        (directory / "U").write_text(f"U at {time}", encoding="utf-8")
    return case


def test_time_directory_still_being_written_is_not_complete(tmp_path: Path) -> None:
    case = _case_with_times(tmp_path, 0, 50, 99)

    complete = checkpoint.latest_complete_time(case, "Time = 99\n\nTime = 100\n")

    assert complete == 50


def test_only_the_two_newest_states_are_kept(tmp_path: Path) -> None:
    case = _case_with_times(tmp_path, 10, 20, 30)
    checkpoints = tmp_path / "checkpoint"

    for time in (10, 20, 30):
        checkpoint.archive_state(case, checkpoints, time, [])

    assert [time for time, _ in checkpoint.list_states(checkpoints)] == [20, 30]
    assert not list(checkpoints.glob("*.part"))


def test_restore_brings_back_mesh_and_newest_state_before_the_last_iteration(tmp_path: Path) -> None:
    case = _case_with_times(tmp_path, 0)
    checkpoints = tmp_path / "checkpoint"
    checkpoint.archive_mesh(case, checkpoints)
    written = _case_with_times(tmp_path / "later", 100, 200)
    for time in (100, 200):
        checkpoint.archive_state(written, checkpoints, time, [])

    resumed = checkpoint.restore(tmp_path / "restored", checkpoints, before=200)

    assert resumed == 100
    assert (tmp_path / "restored" / "processor0" / "0" / "U").exists()
    assert (tmp_path / "restored" / "processor0" / "100" / "U").read_text(encoding="utf-8") == "U at 100"
