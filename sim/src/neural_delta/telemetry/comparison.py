from collections.abc import Sequence
from dataclasses import astuple, dataclass
from pathlib import Path

import numpy as np

from neural_delta.telemetry.fetch import verified_paths
from neural_delta.telemetry.openf1 import CarDataRow, LapRow, LocationRow, RaceControlRow, StintRow, parse_rows
from neural_delta.telemetry.reference_lap import ReferenceLap
from neural_delta.telemetry.selection import SelectedLap, select_fastest_laps
from neural_delta.telemetry.sources import Event, comparison_files, session_files
from neural_delta.telemetry.timed_lap import (
    AlignmentQuality,
    LapRefusedError,
    LapSeries,
    Timeline,
    alignment_quality,
    car_samples,
    follow_positions,
    marked_gaps,
    placed_series,
    position_samples,
)

COMPARISON_REFUSED_GAP_SECONDS = 1.5
COVER_MARGIN_SECONDS = 1.0
LAP_LETTERS = "ABCDEFGH"


@dataclass(frozen=True, slots=True, eq=False)
class ComparisonLap:
    letter: str
    lap_number: int
    compound: str
    lap_time: float
    sector_times: tuple[float, float, float]
    measured: LapSeries
    timeline: Timeline
    gap_distances: tuple[tuple[float, float], ...]
    start_offset: float
    alignment: AlignmentQuality


def load_comparison_laps(data_dir: Path, event: Event, reference: ReferenceLap) -> tuple[ComparisonLap, ...]:
    session, files = session_files(event), comparison_files(event)
    timing = (session.laps, session.stints, session.race_control)
    stored = verified_paths(data_dir, (*timing, *(path for of_lap in files for path in astuple(of_lap))))
    _require_stored(timing, stored)
    selected = select_fastest_laps(
        event,
        parse_rows(LapRow, (data_dir / session.laps).read_bytes()),
        parse_rows(StintRow, (data_dir / session.stints).read_bytes()),
        parse_rows(RaceControlRow, (data_dir / session.race_control).read_bytes()),
    )
    laps: list[ComparisonLap] = []
    for letter, chosen, of_lap in zip(LAP_LETTERS[1:], selected[1:], files, strict=False):
        _require_stored(astuple(of_lap), stored)
        car_data = parse_rows(CarDataRow, (data_dir / of_lap.car_data).read_bytes())
        location = parse_rows(LocationRow, (data_dir / of_lap.location).read_bytes())
        try:
            laps.append(build_comparison_lap(letter, chosen, reference, car_data=car_data, location=location))
        except LapRefusedError as error:
            raise LapRefusedError(error.code, f"lap {letter}: {error.reason}") from None
    return tuple(laps)


def build_comparison_lap(
    letter: str,
    selected: SelectedLap,
    reference: ReferenceLap,
    *,
    car_data: Sequence[CarDataRow],
    location: Sequence[LocationRow],
) -> ComparisonLap:
    if any(row.driver_number != selected.driver_number for row in (*car_data, *location)):
        raise LapRefusedError("wrong_car", "the stored files are of another car, run data fetch with --force")
    duration = selected.duration
    car = car_samples(selected.start, car_data)
    positions = position_samples(selected.start, location)
    car_gaps = marked_gaps(car.times, duration, "car data", COMPARISON_REFUSED_GAP_SECONDS)
    position_gaps = marked_gaps(positions.times, duration, "position", COMPARISON_REFUSED_GAP_SECONDS)

    in_lap = (positions.times >= 0) & (positions.times <= duration)
    quality = alignment_quality(reference.track, reference.transform.apply(positions.values[in_lap]))
    of_the_lap = car.bracketing(-COVER_MARGIN_SECONDS, duration + COVER_MARGIN_SECONDS)
    covering = positions.bracketing(
        min(-COVER_MARGIN_SECONDS, float(of_the_lap.times[0])),
        max(duration + COVER_MARGIN_SECONDS, float(of_the_lap.times[-1])),
    )
    from_finish_line = follow_positions(reference.track, reference.transform, covering)
    start_offset = float(from_finish_line.distance_at(np.array(0.0)))
    timeline = Timeline(from_finish_line.times, from_finish_line.distance - start_offset)
    _, measured, gap_distances = placed_series(of_the_lap, timeline, car_gaps + position_gaps)
    return ComparisonLap(
        letter=letter,
        lap_number=selected.lap_number,
        compound=selected.compound,
        lap_time=duration,
        sector_times=selected.sectors,
        measured=measured,
        timeline=timeline,
        gap_distances=gap_distances,
        start_offset=start_offset,
        alignment=quality,
    )


def _require_stored(paths: tuple[str, ...], stored: frozenset[str]) -> None:
    missing = [path for path in paths if path not in stored]
    if missing:
        raise LapRefusedError(
            "missing_data",
            f"{', '.join(missing)} not in the data directory or the manifest, run neural-delta data fetch first",
        )
