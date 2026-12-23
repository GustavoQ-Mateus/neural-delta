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
    GAP_DECIMALS,
    KMH_PER_METER_PER_SECOND,
    AlignmentQuality,
    LapRefusedError,
    LapSeries,
    Odometer,
    Samples,
    Timeline,
    advancing_positions,
    alignment_quality,
    car_samples,
    marked_gaps,
    odometer,
    position_samples,
    sampled_at,
)
from neural_delta.track.track import FloatArray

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
    car: Samples
    odometer: Odometer
    gaps: tuple[tuple[float, float], ...]
    start_instant: float
    start_disagreement: float
    positions_not_advancing: int
    alignment: AlignmentQuality

    def sampled(self, distance: FloatArray, lap_fraction: FloatArray) -> tuple[LapSeries, FloatArray]:
        instants = self.odometer.time_at(lap_fraction * self.odometer.total)
        return sampled_at(self.car, instants, distance, self.gaps), instants - self.start_instant


def sector_line_errors(reference: ReferenceLap, lap: ComparisonLap) -> tuple[float, float]:
    official = np.cumsum(reference.sector_times[:2])
    lines = reference.timeline.distance_at(official)
    _, times = lap.sampled(lines, reference.lap_fraction(lines))
    errors = (times - reference.timeline.time_at(lines)) - (np.cumsum(lap.sector_times[:2]) - official)
    return float(errors[0]), float(errors[1])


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
    marked_gaps(positions.times, duration, "position", COMPARISON_REFUSED_GAP_SECONDS)

    covering = positions.bracketing(-COVER_MARGIN_SECONDS, duration + COVER_MARGIN_SECONDS)
    along, not_advancing = advancing_positions(reference.track, reference.transform, covering)
    start_instant, disagreement = _start_of_the_lap(along, reference.track.length, duration)
    car_gaps = marked_gaps(car.times - start_instant, duration, "car data", COMPARISON_REFUSED_GAP_SECONDS)

    in_lap = (positions.times >= 0) & (positions.times <= duration)
    speed = car.values[:, 0] / KMH_PER_METER_PER_SECOND
    return ComparisonLap(
        letter=letter,
        lap_number=selected.lap_number,
        compound=selected.compound,
        lap_time=duration,
        sector_times=selected.sectors,
        car=car,
        odometer=odometer(car.times, speed, start_instant, duration),
        gaps=tuple((start + start_instant, end + start_instant) for start, end in car_gaps),
        start_instant=start_instant,
        start_disagreement=disagreement,
        positions_not_advancing=not_advancing,
        alignment=alignment_quality(reference.track, reference.transform.apply(positions.values[in_lap])),
    )


def _start_of_the_lap(along: Timeline, length: float, duration: float) -> tuple[float, float]:
    if along.distance[0] > 0 or along.distance[-1] < length:
        raise LapRefusedError("lap_not_covered", "the position samples do not cross the line at both ends of the lap")
    first, last = along.time_at(np.array([0.0, length]))
    for crossing in (first, last):
        _refuse_a_gap_at_the_line(along.times, float(crossing))
    from_the_finish = float(last) - duration
    return (float(first) + from_the_finish) / 2, abs(from_the_finish - float(first))


def _refuse_a_gap_at_the_line(times: FloatArray, crossing: float) -> None:
    following = max(int(np.searchsorted(times, crossing)), 1)
    gap = round(float(times[following] - times[following - 1]), GAP_DECIMALS)
    if gap > COMPARISON_REFUSED_GAP_SECONDS:
        where = f"a gap of {gap} s where the car crosses the line"
        raise LapRefusedError("telemetry_gap", f"the position has {where}, above {COMPARISON_REFUSED_GAP_SECONDS} s")


def _require_stored(paths: tuple[str, ...], stored: frozenset[str]) -> None:
    missing = [path for path in paths if path not in stored]
    if missing:
        raise LapRefusedError(
            "missing_data",
            f"{', '.join(missing)} not in the data directory or the manifest, run neural-delta data fetch first",
        )
