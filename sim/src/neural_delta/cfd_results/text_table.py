from dataclasses import dataclass
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

HEADER_PREFIX = "#"
COLUMN_NAMES_PREFIX = "# Time"


class MalformedOutputError(Exception):
    def __init__(self, path: Path, reason: str) -> None:
        super().__init__(f"malformed CFD output {path.name}: {reason}")
        self.path = path
        self.reason = reason


@dataclass(frozen=True, slots=True)
class TextTable:
    path: Path
    columns: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]

    def numbers(self, name: str) -> NDArray[np.float64]:
        if name not in self.columns:
            raise MalformedOutputError(self.path, f"no column {name}")
        index = self.columns.index(name)
        try:
            return np.array([row[index] for row in self.rows], dtype=np.float64)
        except ValueError:
            raise MalformedOutputError(self.path, f"column {name} has a value that is not a number") from None


def read_text_table(path: Path) -> TextTable:
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        raise MalformedOutputError(path, "file not found") from None
    column_lines = [line for line in lines if line.startswith(COLUMN_NAMES_PREFIX)]
    if not column_lines:
        raise MalformedOutputError(path, f"no column header line starting with '{COLUMN_NAMES_PREFIX}'")
    columns = tuple(column_lines[-1].removeprefix(HEADER_PREFIX).split())
    rows = tuple(tuple(line.split()) for line in lines if line.strip() and not line.startswith(HEADER_PREFIX))
    for number, row in enumerate(rows, start=1):
        if len(row) != len(columns):
            raise MalformedOutputError(path, f"row {number} has {len(row)} values for {len(columns)} columns")
    return TextTable(path=path, columns=columns, rows=rows)
