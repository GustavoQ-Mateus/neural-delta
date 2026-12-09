import re
import sys
from pathlib import Path

import numpy as np
from numpy.typing import NDArray

PROCESSORS = 6
NEAR_MARGIN = 0.3
WAKE_LENGTH = 10.0
WAKE_HALF_WIDTH = 2.5
GROUND_LAYER = 0.1
SIZE_BANDS = ((0, 0.05), (0.05, 0.1), (0.1, 0.2), (0.2, 0.4), (0.4, 1.0), (1.0, 9))
NON_ORTHOGONALITY_BANDS = ((0, 20), (20, 40), (40, 55), (55, 70), (70, 90))
Floats = NDArray[np.float64]
LIST_HEAD = re.compile(r"internalField\s+nonuniform\s+List<\w+>\s*\n?(\d+)\s*\n\(")
VECTOR = re.compile(r"\(([^()\s]+)\s+([^()\s]+)\s+([^()\s]+)\)")


def read_field(path: Path, vector: bool) -> Floats:
    text = path.read_text(encoding="utf-8")
    head = LIST_HEAD.search(text)
    if head is None:
        raise SystemExit(f"{path} is not a nonuniform ascii field")
    count = int(head.group(1))
    body = text[head.end() :]
    body = body[: body.index("\n)")]
    if vector:
        return np.array(VECTOR.findall(body), dtype=float)[:count]
    return np.array(body.split(), dtype=float)[:count]


def stack(root: Path, name: str, vector: bool) -> Floats:
    return np.concatenate([read_field(root / f"p{processor}" / name, vector) for processor in range(PROCESSORS)])


def car_bounds(stl: Path) -> tuple[Floats, Floats]:
    vertices = np.array(re.findall(rb"vertex\s+(\S+)\s+(\S+)\s+(\S+)", stl.read_bytes()), dtype=float)
    return vertices.min(0), vertices.max(0)


def share(label: str, mask: NDArray[np.bool_], volume: Floats, weighted: Floats, magnitude: Floats) -> None:
    if not mask.any():
        return
    cells = mask.mean() * 100
    volume_share = volume[mask].sum() / volume.sum() * 100
    change_share = weighted[mask].sum() / weighted.sum() * 100
    mean = magnitude[mask].mean()
    print(f"  {label:40s} cells {cells:6.2f}% volume {volume_share:6.2f}% change {change_share:6.2f}% mean {mean:.3e}")


def main(root: Path, stl: Path) -> None:
    centres, volume = stack(root, "C", True), stack(root, "V", False)
    change = stack(root, "U_last", True) - stack(root, "U_prev", True)
    non_orthogonality = stack(root, "nonOrthoAngle", False)
    magnitude = np.linalg.norm(change, axis=1)
    weighted = magnitude * volume
    low, high = car_bounds(stl)
    x, y, z = centres.T
    near = (x >= low[0] - NEAR_MARGIN) & (x <= high[0] + NEAR_MARGIN) & (np.abs(y) <= high[1] + NEAR_MARGIN)
    near &= z <= high[2] + NEAR_MARGIN
    wake = ~near & (x > high[0]) & (x < high[0] + WAKE_LENGTH) & (np.abs(y) < WAKE_HALF_WIDTH) & (z < WAKE_HALF_WIDTH)
    print(f"cells {len(volume)} mean |dU| {magnitude.mean():.3e} max {magnitude.max():.3e}")
    share("near the car", near, volume, weighted, magnitude)
    share("wake", wake, volume, weighted, magnitude)
    share("ground layer", z < low[2] + GROUND_LAYER, volume, weighted, magnitude)
    size = volume ** (1 / 3)
    for first, last in SIZE_BANDS:
        share(f"size [{first},{last})", (size >= first) & (size < last), volume, weighted, magnitude)
    for first, last in NON_ORTHOGONALITY_BANDS:
        band = (non_orthogonality >= first) & (non_orthogonality < last)
        share(f"non-orthogonality [{first},{last})", band, volume, weighted, magnitude)


if __name__ == "__main__":
    main(Path(sys.argv[1]), Path(sys.argv[2]))
