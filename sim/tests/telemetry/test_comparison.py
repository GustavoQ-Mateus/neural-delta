from collections.abc import Sequence
from dataclasses import fields
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from telemetry_cases import (
    EVENT,
    LAP_TIME,
    RIVAL_LAP_TIME,
    SAMPLE_SECONDS,
    SyntheticSession,
    rival_car_data_rows,
    rival_location_rows,
    rival_times,
    store_session,
    track_length,
)

from neural_delta.telemetry.comparison import ComparisonLap, load_comparison_laps
from neural_delta.telemetry.reference_lap import load_reference_lap
from neural_delta.telemetry.sources import comparison_files
from neural_delta.telemetry.timed_lap import LapRefusedError, resampled

GAP_START = 20.0
FIRST_SAMPLE = -5.0
TIME_TOLERANCE_SECONDS = 0.05
MAXIMUM_STEP = 10.0


def load(data_dir: Path, **changes: Any) -> tuple[ComparisonLap, ...]:
    store_session(data_dir, SyntheticSession(**changes))
    return load_comparison_laps(data_dir, EVENT, load_reference_lap(data_dir, EVENT))


def times_with_gap(start: float, length: float) -> np.ndarray:
    times = rival_times(FIRST_SAMPLE)
    kept = times[(times < start - SAMPLE_SECONDS / 2) | (times > start + length + SAMPLE_SECONDS / 2)]
    return np.sort(np.concatenate((kept, [start, start + length])))


def time_at(lap: ComparisonLap, distance: Sequence[float]) -> np.ndarray:
    return lap.timeline.time_at(np.array(distance))


def test_each_other_car_gives_one_lap_named_by_its_position_in_the_order(data_dir: Path) -> None:
    (rival,) = load(data_dir)

    assert (rival.letter, rival.lap_number, rival.compound, rival.lap_time) == ("B", 5, "MEDIUM", RIVAL_LAP_TIME)
    assert "driver" not in " ".join(field.name for field in fields(ComparisonLap))


def test_lap_starts_at_distance_zero_and_reaches_the_line_at_about_its_official_time(data_dir: Path) -> None:
    (rival,) = load(data_dir)

    start, end = time_at(rival, [0.0, track_length()])

    assert start == pytest.approx(0.0, abs=1e-9)
    assert end == pytest.approx(RIVAL_LAP_TIME, abs=TIME_TOLERANCE_SECONDS)
    assert abs(rival.start_offset) < 10.0


def test_slower_car_is_behind_the_reference_by_the_difference_of_the_lap_times_at_the_line(data_dir: Path) -> None:
    store_session(data_dir, SyntheticSession())
    reference = load_reference_lap(data_dir, EVENT)
    (rival,) = load_comparison_laps(data_dir, EVENT, reference)
    line = np.array([reference.track.length])

    difference = rival.timeline.time_at(line) - reference.timeline.time_at(line)

    assert difference[0] == pytest.approx(RIVAL_LAP_TIME - LAP_TIME, abs=TIME_TOLERANCE_SECONDS)


@pytest.mark.parametrize("channel", ["rival_car_data", "rival_location"])
def test_gap_above_the_limit_of_the_reference_is_marked_in_a_comparison_lap(data_dir: Path, channel: str) -> None:
    rows = rival_car_data_rows if channel == "rival_car_data" else rival_location_rows

    (rival,) = load(data_dir, **{channel: rows(times_with_gap(GAP_START, 1.4))})

    ((start, end),) = rival.gap_distances
    samples = resampled(rival.measured, track_length(), MAXIMUM_STEP, rival.gap_distances)
    assert samples.interpolated.tolist() == [start < distance < end for distance in samples.distance.tolist()]
    assert samples.interpolated.any()


@pytest.mark.parametrize("channel", ["rival_car_data", "rival_location"])
def test_gap_above_one_and_a_half_seconds_refuses_only_the_comparison_lap(data_dir: Path, channel: str) -> None:
    rows = rival_car_data_rows if channel == "rival_car_data" else rival_location_rows
    store_session(data_dir, SyntheticSession(**{channel: rows(times_with_gap(GAP_START, 1.51))}))
    reference = load_reference_lap(data_dir, EVENT)

    with pytest.raises(LapRefusedError, match="lap B: .*gap of 1.51 s") as raised:
        load_comparison_laps(data_dir, EVENT, reference)

    assert raised.value.code == "telemetry_gap"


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
