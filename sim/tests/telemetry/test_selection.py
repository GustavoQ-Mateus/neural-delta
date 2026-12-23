from dataclasses import replace
from typing import Any

import pytest
from telemetry_cases import EVENT, LAP_NUMBER, LAP_TIME, lap_row, race_control_row, stint_row

from neural_delta.telemetry.openf1 import LapRow, RaceControlRow, StintRow
from neural_delta.telemetry.selection import SelectionError, deleted_laps, select_fastest_laps, select_reference_lap

DELETED_WITH_TIME = "CAR 30 (SYN) TIME 1:34.481 DELETED - TRACK LIMITS AT TURN 1 LAP 6 16:07:36"
DELETED_WITHOUT_TIME = "CAR 11 (SYN) LAP DELETED - TRACK LIMITS AT TURN 1 LAP 11 16:15:02 (PIT)"
REINSTATED = "CAR 30 (SYN) TIME 1:34.481 REINSTATED - TRACK LIMITS AT TURN 1 LAP 6 16:07:36"


def messages(*texts: str) -> list[RaceControlRow]:
    return [RaceControlRow.model_validate(race_control_row(text)) for text in texts]


def selection(
    laps: list[dict[str, Any]],
    stints: list[dict[str, Any]],
    texts: tuple[str, ...] = (),
) -> tuple[int, int]:
    chosen = select_reference_lap(
        [LapRow.model_validate(row) for row in laps],
        [StintRow.model_validate(row) for row in stints],
        messages(*texts),
    )
    return chosen.driver_number, chosen.lap_number


def test_both_forms_of_deletion_message_are_read() -> None:
    assert deleted_laps(messages(DELETED_WITH_TIME, DELETED_WITHOUT_TIME)) == {(30, 6), (11, 11)}


def test_reinstated_lap_counts_again() -> None:
    assert deleted_laps(messages(DELETED_WITH_TIME, REINSTATED)) == frozenset()


@pytest.mark.parametrize("text", ["LAP DELETED - TRACK LIMITS", "CAR 30 (SYN) LAP DELETED - TRACK LIMITS"])
def test_deletion_message_that_cannot_be_read_stops_the_selection(text: str) -> None:
    with pytest.raises(SelectionError, match="race control"):
        deleted_laps(messages(text))


def test_fastest_deleted_lap_loses_to_the_next_one() -> None:
    laps = [lap_row(6, 30, 70.0), lap_row(7, 30, 71.0)]

    assert selection(laps, [stint_row(30, "SOFT")], (DELETED_WITH_TIME,)) == (30, 7)


@pytest.mark.parametrize("compound", ["INTERMEDIATE", "WET", "UNKNOWN"])
def test_lap_on_tyres_that_are_not_dry_is_not_chosen(compound: str) -> None:
    laps = [lap_row(3, 30, 70.0), lap_row(3, 40, 71.0)]

    assert selection(laps, [stint_row(30, compound), stint_row(40, "HARD")]) == (40, 3)


def test_out_lap_and_lap_without_time_are_not_chosen() -> None:
    laps = [lap_row(1, 30, 60.0, is_pit_out_lap=True), lap_row(2, 30, None), lap_row(3, 30, 72.0)]

    assert selection(laps, [stint_row(30, "SOFT")]) == (30, 3)


def test_fastest_lap_without_sector_times_is_refused() -> None:
    laps = [lap_row(3, 30, 70.0, duration_sector_2=None)]

    with pytest.raises(SelectionError, match="sector"):
        selection(laps, [stint_row(30, "SOFT")])


def test_session_without_a_usable_lap_is_refused() -> None:
    with pytest.raises(SelectionError, match="no timed lap"):
        selection([lap_row(3, 30, 70.0)], [stint_row(30, "WET")])


def test_fastest_laps_are_one_per_car_without_the_deleted_ones_with_the_reference_first() -> None:
    laps = [
        lap_row(LAP_NUMBER, 30, LAP_TIME),
        lap_row(6, 40, LAP_TIME + 1),
        lap_row(7, 40, LAP_TIME + 2),
        lap_row(8, 50, LAP_TIME + 3),
        lap_row(9, 50, LAP_TIME + 4),
        lap_row(5, 60, LAP_TIME + 5),
    ]
    texts = ("CAR 40 (SYN) LAP DELETED - TRACK LIMITS LAP 6 16:07:36",)

    chosen = select_fastest_laps(
        replace(EVENT, compared_cars=3),
        [LapRow.model_validate(row) for row in laps],
        [StintRow.model_validate(stint_row(car, "SOFT")) for car in (30, 40, 50, 60)],
        messages(*texts),
    )

    assert [(lap.driver_number, lap.lap_number) for lap in chosen] == [(30, LAP_NUMBER), (40, 7), (50, 8)]


def session_of(laps: list[dict[str, Any]], compared_cars: int) -> list[int]:
    cars = {int(row["driver_number"]) for row in laps}
    chosen = select_fastest_laps(
        replace(EVENT, compared_cars=compared_cars),
        [LapRow.model_validate(row) for row in laps],
        [StintRow.model_validate(stint_row(car, "SOFT")) for car in cars],
        [],
    )
    return [lap.driver_number for lap in chosen]


def test_incomplete_lap_of_a_car_that_is_not_compared_does_not_refuse_the_selection() -> None:
    laps = [
        lap_row(LAP_NUMBER, 30, LAP_TIME),
        lap_row(2, 40, LAP_TIME + 1),
        lap_row(2, 50, LAP_TIME + 2, duration_sector_1=None),
    ]

    assert session_of(laps, compared_cars=2) == [30, 40]


def test_incomplete_lap_of_a_compared_car_names_its_position_in_the_order_and_not_the_car() -> None:
    laps = [lap_row(LAP_NUMBER, 30, LAP_TIME), lap_row(2, 44, LAP_TIME + 1, date_start=None)]

    with pytest.raises(SelectionError, match="position 2 in the order") as raised:
        session_of(laps, compared_cars=8)

    assert "44" not in raised.value.reason
