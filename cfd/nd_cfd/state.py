import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

STATE_FILE = "run-state.json"


@dataclass(slots=True)
class RunState:
    geometry_version: str
    mode: str
    mesh: str
    cores: int
    stl_sha256: str
    started_at: str
    openfoam_package: str
    mesh_cell_count: int = 0
    resumed_from: list[int] = field(default_factory=list[int])

    def identity(self) -> tuple[str, str, str, int, str]:
        return (self.geometry_version, self.mode, self.mesh, self.cores, self.stl_sha256)


def save_state(case: Path, state: RunState) -> None:
    (case / STATE_FILE).write_text(json.dumps(asdict(state), indent=2) + "\n", encoding="utf-8")


def load_state(case: Path) -> RunState:
    return RunState(**json.loads((case / STATE_FILE).read_text(encoding="utf-8")))
