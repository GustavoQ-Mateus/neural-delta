from pathlib import Path


def merge_segments(function_directory: Path, file_name: str) -> str:
    segments = sorted(
        (float(directory.name), directory / file_name)
        for directory in function_directory.iterdir()
        if (directory / file_name).is_file()
    )
    if not segments:
        raise FileNotFoundError(f"no {file_name} under {function_directory}")
    header: list[str] = []
    rows: dict[float, str] = {}
    for start, path in segments:
        rows = {time: row for time, row in rows.items() if time <= start}
        segment_header, segment_rows = _read_segment(path)
        header = segment_header or header
        rows.update(segment_rows)
    return "".join([*header, *(rows[time] for time in sorted(rows))])


def _read_segment(path: Path) -> tuple[list[str], dict[float, str]]:
    header: list[str] = []
    rows: dict[float, str] = {}
    previous = float("-inf")
    for line in path.read_text(encoding="utf-8").splitlines(keepends=True):
        if not line.endswith("\n"):
            break
        if line.startswith("#"):
            header.append(line)
            continue
        words = line.split()
        if not words:
            continue
        time = float(words[0])
        if time <= previous:
            break
        previous = time
        rows[time] = line
    return header, rows
