from pathlib import Path

from nd_cfd.segments import merge_segments


def _write(directory: Path, start: int, content: str) -> None:
    segment = directory / str(start)
    segment.mkdir(parents=True)
    (segment / "coefficient.dat").write_text(content, encoding="utf-8")


def test_rows_after_the_restart_point_come_from_the_resumed_segment(tmp_path: Path) -> None:
    _write(tmp_path, 0, "# Time Cd\n1 a\n2 b\n3 lost\n4 lost\n")
    _write(tmp_path, 2, "# Time Cd\n3 c\n4 d\n")

    merged = merge_segments(tmp_path, "coefficient.dat")

    assert merged == "# Time Cd\n1 a\n2 b\n3 c\n4 d\n"


def test_truncated_last_line_of_an_interrupted_segment_is_dropped(tmp_path: Path) -> None:
    _write(tmp_path, 0, "# Time Cd\n1 a\n2 b\n3")

    merged = merge_segments(tmp_path, "coefficient.dat")

    assert merged == "# Time Cd\n1 a\n2 b\n"
