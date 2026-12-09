from pathlib import Path

import pytest

from nd_cfd import checkpoint, settings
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
    checkpoint.archive_mesh(previous, work / "checkpoint")
    job = Job("CORNER_MODE", settings.MESH_LEVELS["coarse"], cores=4, iterations=300, checkpoint_seconds=600)

    with pytest.raises(ResumeError):
        execute(geometry, job, work)
