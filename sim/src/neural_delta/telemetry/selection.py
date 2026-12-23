import re
from collections.abc import Iterator, Sequence
from dataclasses import dataclass
from datetime import datetime

from neural_delta.telemetry.openf1 import LapRow, RaceControlRow, StintRow
from neural_delta.telemetry.sources import Event

DRY_COMPOUNDS = ("SOFT", "MEDIUM", "HARD")
CAR_AND_LAP = re.compile(r"CAR (?P<car>\d+) \(\w+\) .*?\b(?:DELETED|REINSTATED)\b.*?\bLAP (?P<lap>\d+)\b")


class SelectionError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"reference lap refused: {reason}")
        self.reason = reason


@dataclass(frozen=True, slots=True)
class SelectedLap:
    driver_number: int
    lap_number: int
    start: datetime
    duration: float
    sectors: tuple[float, float, float]
    compound: str


def deleted_laps(messages: Sequence[RaceControlRow]) -> frozenset[tuple[int, int]]:
    deleted: set[tuple[int, int]] = set()
    for row in sorted(messages, key=lambda row: row.date):
        removes = "DELETED" in row.message
        if not removes and "REINSTATED" not in row.message:
            continue
        found = CAR_AND_LAP.search(row.message)
        if found is None:
            raise SelectionError(f"cannot read the car and the lap of a race control message of {row.date.isoformat()}")
        lap = (int(found["car"]), int(found["lap"]))
        if removes:
            deleted.add(lap)
        else:
            deleted.discard(lap)
    return frozenset(deleted)


def select_expected_lap(
    event: Event,
    laps: Sequence[LapRow],
    stints: Sequence[StintRow],
    messages: Sequence[RaceControlRow],
) -> SelectedLap:
    lap = select_reference_lap(laps, stints, messages)
    if (lap.lap_number, lap.duration) != (event.expected_lap_number, event.expected_lap_time):
        raise SelectionError(
            f"the data now points to lap {lap.lap_number} of {lap.duration} s, "
            f"and not to lap {event.expected_lap_number} of {event.expected_lap_time} s"
        )
    return lap


def select_reference_lap(
    laps: Sequence[LapRow],
    stints: Sequence[StintRow],
    messages: Sequence[RaceControlRow],
) -> SelectedLap:
    for lap, compound in _timed_dry_laps(laps, stints, messages):
        return _complete(lap, compound)
    raise SelectionError("the session has no timed lap on dry tyres that was not deleted")


def select_fastest_laps(
    event: Event,
    laps: Sequence[LapRow],
    stints: Sequence[StintRow],
    messages: Sequence[RaceControlRow],
) -> tuple[SelectedLap, ...]:
    reference = select_expected_lap(event, laps, stints, messages)
    best: dict[int, tuple[LapRow, str]] = {}
    for lap, compound in _timed_dry_laps(laps, stints, messages):
        best.setdefault(lap.driver_number, (lap, compound))
    others = [found for car, found in best.items() if car != reference.driver_number]
    compared = enumerate(others[: event.compared_cars - 1], start=2)
    return (reference, *(_compared(position, *found) for position, found in compared))


def _compared(position: int, lap: LapRow, compound: str) -> SelectedLap:
    try:
        return _complete(lap, compound)
    except SelectionError as error:
        raise SelectionError(f"position {position} in the order: {error.reason}") from None


def _timed_dry_laps(
    laps: Sequence[LapRow],
    stints: Sequence[StintRow],
    messages: Sequence[RaceControlRow],
) -> Iterator[tuple[LapRow, str]]:
    deleted = deleted_laps(messages)
    candidates = sorted(
        (lap for lap in laps if lap.lap_duration is not None and not lap.is_pit_out_lap),
        key=lambda lap: (lap.lap_duration, lap.lap_number, lap.driver_number),
    )
    for lap in candidates:
        compound = _compound(lap, stints)
        if (lap.driver_number, lap.lap_number) in deleted or compound is None or compound not in DRY_COMPOUNDS:
            continue
        yield lap, compound


def _compound(lap: LapRow, stints: Sequence[StintRow]) -> str | None:
    for stint in stints:
        if stint.driver_number == lap.driver_number and stint.lap_start <= lap.lap_number <= stint.lap_end:
            return stint.compound
    return None


def _complete(lap: LapRow, compound: str) -> SelectedLap:
    sectors = (lap.duration_sector_1, lap.duration_sector_2, lap.duration_sector_3)
    first, second, third = sectors
    if lap.date_start is None or lap.lap_duration is None or first is None or second is None or third is None:
        raise SelectionError("a chosen dry lap has no start time or no sector times")
    return SelectedLap(
        driver_number=lap.driver_number,
        lap_number=lap.lap_number,
        start=lap.date_start,
        duration=lap.lap_duration,
        sectors=(first, second, third),
        compound=compound,
    )
