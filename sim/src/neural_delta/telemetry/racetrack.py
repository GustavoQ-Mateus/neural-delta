import numpy as np
from numpy.typing import NDArray

from neural_delta.telemetry.openf1 import MalformedDataError
from neural_delta.track.track import InvalidTrackError, Track

CENTERLINE_HEADER = "# x_m,y_m,w_tr_right_m,w_tr_left_m"
RACELINE_HEADER = "# x_m,y_m"
MINIMUM_POINTS = 100
MAXIMUM_POINTS = 4999
MAXIMUM_COORDINATE = 100_000.0
MAXIMUM_WIDTH = 50.0


def read_track(content: bytes) -> Track:
    table = _read_table(content, CENTERLINE_HEADER)
    widths = table[:, 2:]
    if (widths <= 0).any() or (widths > MAXIMUM_WIDTH).any():
        raise MalformedDataError((f"widths must be above 0 and up to {MAXIMUM_WIDTH} m",))
    try:
        return Track.from_centerline(table[:, :2], left_width=table[:, 3], right_width=table[:, 2])
    except InvalidTrackError as error:
        raise MalformedDataError((str(error),)) from None


def read_line(content: bytes) -> NDArray[np.float64]:
    return _read_table(content, RACELINE_HEADER)


def _read_table(content: bytes, header: str) -> NDArray[np.float64]:
    try:
        first, *rows = content.decode("utf-8").splitlines()
        if first.strip() != header:
            raise MalformedDataError((f"the header must be {header}",))
        cells = [[float(cell) for cell in row.split(",")] for row in rows if row.strip()]
        table = np.array(cells, dtype=np.float64)
    except (UnicodeDecodeError, ValueError) as error:
        if isinstance(error, MalformedDataError):
            raise
        raise MalformedDataError(("the file is not a table of numbers",)) from None
    columns = header.count(",") + 1
    if table.ndim != 2 or table.shape[1] != columns or not MINIMUM_POINTS <= len(table) <= MAXIMUM_POINTS:
        raise MalformedDataError((f"expected {MINIMUM_POINTS} to {MAXIMUM_POINTS} rows of {columns} numbers",))
    if not np.isfinite(table).all() or (np.abs(table[:, :2]) > MAXIMUM_COORDINATE).any():
        raise MalformedDataError(("coordinates must be finite and inside the expected range",))
    return table
