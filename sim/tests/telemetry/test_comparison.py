from dataclasses import fields, replace
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from telemetry_cases import (
    CORNERS,
    DRIVER_NUMBER,
    EVENT,
    LAP_NUMBER,
    LAP_TIME,
    PADDING_SECONDS,
    RIVAL_LAP_TIME,
    RIVAL_NUMBER,
    SAMPLE_SECONDS,
    SyntheticSession,
    braking_lap,
    braking_rows,
    lap_row,
    rival_car_data_rows,
    rival_location_rows,
    rival_times,
    store_session,
)

from neural_delta.telemetry.comparison import ComparisonLap, load_comparison_laps, sector_line_errors
from neural_delta.telemetry.reference_lap import ReferenceLap, load_reference_lap
from neural_delta.telemetry.sources import comparison_files
from neural_delta.telemetry.timed_lap import LapRefusedError, LapSeries

GAP_START = 20.0
FIRST_SAMPLE = -5.0
TIME_TOLERANCE_SECONDS = 0.05
MAXIMUM_STEP = 10.0
SYNTHETIC_SEED = 20261223
SYNTHETIC_SAMPLE_SECONDS = 0.25
RIVAL_CORNER_FACTORS = (0.97, 1.01, 0.98, 0.96, 1.02, 0.97, 0.99)
RIVAL_BRAKING = 42.0
START_ERROR_SECONDS = 0.2


def load(data_dir: Path, **changes: Any) -> tuple[ComparisonLap, ...]:
    store_session(data_dir, SyntheticSession(**changes))
    return load_comparison_laps(data_dir, EVENT, load_reference_lap(data_dir, EVENT))


def times_with_gap(start: float, length: float) -> np.ndarray:
    times = rival_times(FIRST_SAMPLE)
    kept = times[(times < start - SAMPLE_SECONDS / 2) | (times > start + length + SAMPLE_SECONDS / 2)]
    return np.sort(np.concatenate((kept, [start, start + length])))


def on_the_grid(reference: ReferenceLap, lap: ComparisonLap) -> tuple[LapSeries, np.ndarray]:
    grid = reference.resampled(MAXIMUM_STEP).distance
    return lap.sampled(grid, reference.lap_fraction(grid))


def loaded(data_dir: Path, **changes: Any) -> tuple[ReferenceLap, ComparisonLap]:
    store_session(data_dir, SyntheticSession(**changes))
    reference = load_reference_lap(data_dir, EVENT)
    (rival,) = load_comparison_laps(data_dir, EVENT, reference)
    return reference, rival


def synthetic_times(first_phase: float, duration: float) -> np.ndarray:
    return np.arange(-PADDING_SECONDS + first_phase, duration + PADDING_SECONDS, SYNTHETIC_SAMPLE_SECONDS)


def braking_session(data_dir: Path) -> tuple[ReferenceLap, ComparisonLap, np.ndarray]:
    of_a = braking_lap((1.0,) * len(CORNERS))
    of_b = braking_lap(RIVAL_CORNER_FACTORS, RIVAL_BRAKING)
    phases = np.random.default_rng(SYNTHETIC_SEED).uniform(0.0, SYNTHETIC_SAMPLE_SECONDS, size=4)
    car_data, location = braking_rows(
        of_a, synthetic_times(phases[0], of_a.duration), synthetic_times(phases[1], of_a.duration)
    )
    rival_car_data, rival_location = braking_rows(
        of_b,
        synthetic_times(phases[2], of_b.duration),
        synthetic_times(phases[3], of_b.duration),
        driver=RIVAL_NUMBER,
        start_error=START_ERROR_SECONDS,
    )
    lap_times = (round(of_a.duration, 3), round(of_b.duration, 3))
    session = SyntheticSession(
        laps=[lap_row(LAP_NUMBER, DRIVER_NUMBER, lap_times[0]), lap_row(5, RIVAL_NUMBER, lap_times[1])],
        car_data=car_data,
        location=location,
        rival_car_data=rival_car_data,
        rival_location=rival_location,
    )
    store_session(data_dir, session)
    event = replace(EVENT, expected_lap_time=lap_times[0])
    reference = load_reference_lap(data_dir, event)
    (rival,) = load_comparison_laps(data_dir, event, reference)
    grid = reference.resampled(MAXIMUM_STEP).distance
    true_difference = of_b.time_at(grid) - of_a.time_at(grid)
    return reference, rival, true_difference


def test_each_other_car_gives_one_lap_named_by_its_position_in_the_order(data_dir: Path) -> None:
    (rival,) = load(data_dir)

    assert (rival.letter, rival.lap_number, rival.compound, rival.lap_time) == ("B", 5, "MEDIUM", RIVAL_LAP_TIME)
    assert "driver" not in " ".join(field.name for field in fields(ComparisonLap))


def test_time_starts_at_zero_and_ends_at_the_official_lap_time(data_dir: Path) -> None:
    reference, rival = loaded(data_dir)

    _, times = rival.sampled(np.array([0.0, reference.track.length]), np.array([0.0, 1.0]))

    assert times.tolist() == pytest.approx([0.0, RIVAL_LAP_TIME], abs=1e-6)


def test_time_increases_with_the_distance_from_the_start_of_the_lap(data_dir: Path) -> None:
    reference, rival = loaded(data_dir)

    _, times = on_the_grid(reference, rival)

    assert times[0] == pytest.approx(0.0, abs=1e-3)
    assert (np.diff(times) > 0).all()


def test_slower_car_is_behind_the_reference_all_along_the_lap(data_dir: Path) -> None:
    reference, rival = loaded(data_dir)
    grid = reference.resampled(MAXIMUM_STEP).distance

    _, times = on_the_grid(reference, rival)

    difference = times - reference.timeline.time_at(grid)
    expected = (RIVAL_LAP_TIME - LAP_TIME) * reference.timeline.time_at(grid) / LAP_TIME
    assert difference == pytest.approx(expected, abs=TIME_TOLERANCE_SECONDS)


def test_time_of_a_braking_lap_on_the_same_path_stays_within_five_hundredths(data_dir: Path) -> None:
    reference, rival, true_difference = braking_session(data_dir)
    grid = reference.resampled(MAXIMUM_STEP).distance

    _, times = on_the_grid(reference, rival)

    error = times - reference.timeline.time_at(grid) - true_difference
    assert np.abs(true_difference).max() > 0.3
    assert np.abs(error).max() <= TIME_TOLERANCE_SECONDS


def test_start_instant_of_the_source_is_corrected_by_the_position(data_dir: Path) -> None:
    _, rival, _ = braking_session(data_dir)

    assert rival.start_instant == pytest.approx(START_ERROR_SECONDS, abs=TIME_TOLERANCE_SECONDS)
    assert rival.start_disagreement < TIME_TOLERANCE_SECONDS


def test_difference_at_the_sector_lines_matches_the_official_sector_times(data_dir: Path) -> None:
    reference, rival = loaded(data_dir)

    first, second = sector_line_errors(reference, rival)

    assert abs(first) <= TIME_TOLERANCE_SECONDS
    assert abs(second) <= TIME_TOLERANCE_SECONDS


def test_gap_of_the_car_data_above_the_limit_of_the_reference_is_marked(data_dir: Path) -> None:
    reference, rival = loaded(data_dir, rival_car_data=rival_car_data_rows(times_with_gap(GAP_START, 1.4)))

    samples, times = on_the_grid(reference, rival)

    instants = times + rival.start_instant
    assert samples.interpolated.tolist() == [GAP_START < at < GAP_START + 1.4 for at in instants.tolist()]
    assert samples.interpolated.any()


def test_gap_of_the_position_changes_no_value_and_is_not_marked(data_dir: Path) -> None:
    reference, rival = loaded(data_dir, rival_location=rival_location_rows(times_with_gap(GAP_START, 1.4)))

    samples, _ = on_the_grid(reference, rival)

    assert not samples.interpolated.any()


@pytest.mark.parametrize("channel", ["rival_car_data", "rival_location"])
def test_gap_above_one_and_a_half_seconds_refuses_only_the_comparison_lap(data_dir: Path, channel: str) -> None:
    rows = rival_car_data_rows if channel == "rival_car_data" else rival_location_rows
    store_session(data_dir, SyntheticSession(**{channel: rows(times_with_gap(GAP_START, 1.51))}))
    reference = load_reference_lap(data_dir, EVENT)

    with pytest.raises(LapRefusedError, match="lap B: .*gap of 1.51 s") as raised:
        load_comparison_laps(data_dir, EVENT, reference)

    assert raised.value.code == "telemetry_gap"


def stamped_late(rows: list[dict[str, Any]], seconds: float) -> list[dict[str, Any]]:
    shift = timedelta(seconds=seconds)
    return [row | {"date": (datetime.fromisoformat(row["date"]) + shift).isoformat()} for row in rows]


@pytest.mark.parametrize(
    ("gap_start", "start_error"),
    [(-1.7, -START_ERROR_SECONDS), (RIVAL_LAP_TIME - 0.2, START_ERROR_SECONDS)],
    ids=["first_crossing", "last_crossing"],
)
def test_position_gap_above_the_limit_where_the_car_crosses_the_line_refuses_the_lap(
    data_dir: Path,
    gap_start: float,
    start_error: float,
) -> None:
    location = stamped_late(rival_location_rows(times_with_gap(gap_start, 1.9)), start_error)
    car_data = stamped_late(rival_car_data_rows(), start_error)

    with pytest.raises(LapRefusedError, match="lap B: .*crosses the line") as raised:
        load(data_dir, rival_location=location, rival_car_data=car_data)

    assert raised.value.code == "telemetry_gap"


def test_position_sample_going_backwards_is_counted_and_does_not_refuse_the_lap(data_dir: Path) -> None:
    rows = rival_location_rows()
    at = len(rows) // 2
    rows[at] = rows[at] | {"x": rows[at - 2]["x"], "y": rows[at - 2]["y"]}

    reference, rival = loaded(data_dir, rival_location=rows)

    assert rival.positions_not_advancing == 1
    assert on_the_grid(reference, rival)[1][-1] < RIVAL_LAP_TIME


@pytest.mark.parametrize("channel", ["rival_car_data", "rival_location"])
def test_samples_that_stop_before_the_end_of_the_lap_refuse_the_comparison_lap(data_dir: Path, channel: str) -> None:
    rows = rival_car_data_rows if channel == "rival_car_data" else rival_location_rows
    times = rival_times(FIRST_SAMPLE)

    with pytest.raises(LapRefusedError, match="lap B: ") as raised:
        load(data_dir, **{channel: rows(times[times < RIVAL_LAP_TIME - 2.0])})

    assert raised.value.code == "lap_not_covered"


def test_files_of_another_car_are_refused_without_naming_it(data_dir: Path) -> None:
    with pytest.raises(LapRefusedError, match="another car") as raised:
        load(data_dir, rival_location=SyntheticSession().location)

    assert "77" not in str(raised.value) and "88" not in str(raised.value)


def test_comparison_lap_without_its_files_says_which_command_to_run(data_dir: Path) -> None:
    store_session(data_dir, SyntheticSession())
    reference = load_reference_lap(data_dir, EVENT)
    (data_dir / comparison_files(EVENT)[0].location).unlink()

    with pytest.raises(LapRefusedError, match="data fetch") as raised:
        load_comparison_laps(data_dir, EVENT, reference)

    assert raised.value.code == "missing_data"
