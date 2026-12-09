from collections.abc import Iterator
from itertools import batched
from pathlib import Path
from xml.etree import ElementTree

HEADER = "track,x,y,z,U_x,U_y,U_z"


def streamlines_csv(vtp_file: Path) -> str:
    piece = ElementTree.parse(vtp_file).find("PolyData/Piece")
    if piece is None:
        raise ValueError(f"{vtp_file.name} has no PolyData piece")
    points = list(batched(_values(piece, "Points/DataArray[@Name='Points']"), 3, strict=True))
    velocities = list(batched(_values(piece, "PointData/DataArray[@Name='U']"), 3, strict=True))
    connectivity = [int(value) for value in _values(piece, "Lines/DataArray[@Name='connectivity']")]
    offsets = [int(value) for value in _values(piece, "Lines/DataArray[@Name='offsets']")]
    rows = (
        ",".join([str(track), *points[index], *velocities[index]])
        for track, indices in enumerate(_tracks(connectivity, offsets))
        for index in indices
    )
    return "\n".join([HEADER, *rows]) + "\n"


def _values(piece: ElementTree.Element, path: str) -> list[str]:
    array = piece.find(path)
    if array is None or array.get("format") != "ascii":
        raise ValueError(f"missing ASCII array {path}")
    return (array.text or "").split()


def _tracks(connectivity: list[int], offsets: list[int]) -> Iterator[list[int]]:
    start = 0
    for end in offsets:
        yield connectivity[start:end]
        start = end
