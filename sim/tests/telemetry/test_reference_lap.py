from dataclasses import fields
from datetime import date
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from telemetry_cases import (
    EVENT,
    FINISH_LINE,
    LAP_TIME,
    PADDING_SECONDS,
    SAMPLE_SECONDS,
    SyntheticSession,
    car_data_rows,
    car_position,
    lap_row,
    location_rows,
    position_at,
    sample_times,
    stamp,
    store_session,
    track_length,
    weather_row,
)

from neural_delta.telemetry.alignment import RigidTransform, align_to_track
from neural_delta.telemetry.racetrack import read_track
from neural_delta.telemetry.reference_lap import (
    REFUSED_GAP_SECONDS,
    ReferenceLap,
    load_reference_lap,
)
from neural_delta.telemetry.selection import SelectionError
from neural_delta.telemetry.timed_lap import LapRefusedError, LapSeries, Odometer, Timeline, marked_gaps

MAXIMUM_DISPLACEMENT = 0.1
GAP_START = 20.0
FIRST_SAMPLE = -PADDING_SECONDS


def load(data_dir: Path, **changes: Any) -> ReferenceLap:
    store_session(data_dir, SyntheticSession(**changes))
    return load_reference_lap(data_dir, EVENT)


def times_with_gap(first: float, start: float, length: float) -> np.ndarray:
    times = sample_times(first)
    kept = times[(times < start - SAMPLE_SECONDS / 2) | (times > start + length + SAMPLE_SECONDS / 2)]
    return np.sort(np.concatenate((kept, [start, start + length])))


def series_times(gap: float) -> np.ndarray:
    return np.array([-0.2, 0.0, 0.3, 0.3 + gap, 0.6 + gap, 70.0])


@pytest.mark.parametrize("angle", [0.003, 0.4, np.pi - 0.05, -2.0])
def test_known_rotation_and_translation_are_recovered(angle: float) -> None:
    track = read_track(SyntheticSession().files()["centerline"])
    original = position_at(np.arange(FINISH_LINE, FINISH_LINE + track_length(), 15.0))
    moved = np.round(car_position(original, angle) * 10) / 10

    transform = align_to_track(moved, track)

    displacement = np.linalg.norm(transform.apply(car_position(original, angle)) - original, axis=1)
    assert displacement.max() <= MAXIMUM_DISPLACEMENT


def test_lap_has_the_official_time_the_compound_and_the_local_date(reference: ReferenceLap) -> None:
    assert (reference.lap_time, reference.compound, reference.session) == (LAP_TIME, "SOFT", "practice_2")
    assert (reference.season, reference.local_date) == (2026, date(2026, 11, 6))
    assert sum(reference.sector_times) == pytest.approx(LAP_TIME, abs=0.001)
    assert reference.air_pressure == pytest.approx(92550.0)
    assert reference.air_temperature == pytest.approx(293.15)


def test_distance_starts_at_the_position_of_the_car_when_the_lap_started(reference: ReferenceLap) -> None:
    finish = position_at(np.array([FINISH_LINE]))[0]

    assert np.linalg.norm(reference.track.centerline[0] - finish) < 0.5
    assert reference.track.distance[0] == 0.0
    assert reference.alignment.median_offset < 0.1
    assert reference.alignment.outside_fraction == 0.0


def test_distance_by_the_integral_of_speed_agrees_with_the_line(reference: ReferenceLap) -> None:
    check = reference.distance_check

    assert check.integrated_speed == pytest.approx(check.minimum_curvature_line, rel=0.01)
    assert check.centerline == pytest.approx(track_length(), abs=0.1)
    assert abs(check.closure_error) < 1.0
    assert abs(check.time_lag) <= 0.02


def test_measured_distance_advances_with_the_speed_up_to_both_ends(reference: ReferenceLap) -> None:
    measured = reference.measured
    advanced = np.diff(measured.distance)
    expected = (measured.speed[1:] + measured.speed[:-1]) / 2 * SAMPLE_SECONDS

    assert advanced == pytest.approx(expected, abs=1.0)
    assert measured.distance[0] < 0 < reference.track.length < measured.distance[-1]


def test_resampled_lap_has_a_constant_step_of_at_most_ten_meters(reference: ReferenceLap) -> None:
    lap = reference.resampled(10.0)
    steps = np.diff(lap.distance)

    assert lap.distance[0] == 0.0
    assert steps.max() <= 10.0
    assert np.ptp(steps) < 1e-6
    assert reference.track.length - lap.distance[-1] == pytest.approx(steps[0])
    assert not lap.interpolated.any()
    assert reference.maximum_speed == pytest.approx(lap.speed.max(), abs=0.2)
    assert set(np.unique(lap.brake)) <= {False, True}


def test_reference_lap_carries_no_position_of_the_car() -> None:
    assert [field.name for field in fields(Timeline)] == ["times", "distance"]
    assert [field.name for field in fields(RigidTransform)] == ["rotation", "translation"]
    assert [field.name for field in fields(LapSeries)] == [
        "distance",
        "speed",
        "throttle",
        "brake",
        "gear",
        "interpolated",
    ]
    assert [field.name for field in fields(ReferenceLap)] == [
        "season",
        "local_date",
        "session",
        "lap_number",
        "compound",
        "lap_time",
        "sector_times",
        "track",
        "minimum_curvature_line",
        "measured",
        "gap_distances",
        "air_pressure",
        "air_temperature",
        "transform",
        "timeline",
        "odometer",
        "alignment",
        "distance_check",
    ]
    assert [field.name for field in fields(Odometer)] == ["times", "driven"]


def test_position_reported_late_is_measured_as_a_positive_time_lag(data_dir: Path) -> None:
    rows = location_rows()
    for row, late in zip(rows, sample_times(FIRST_SAMPLE + 0.1) + 0.2, strict=True):
        row["date"] = stamp(float(late))

    lap = load(data_dir, location=rows)

    assert lap.distance_check.time_lag == pytest.approx(0.2, abs=0.03)


@pytest.mark.parametrize("gap", [0.5, 0.2])
def test_gap_of_up_to_half_a_second_is_not_marked(gap: float) -> None:
    assert marked_gaps(series_times(gap), 0.6 + gap, "car data", REFUSED_GAP_SECONDS) == []


@pytest.mark.parametrize("gap", [0.51, 1.0])
def test_gap_above_half_a_second_and_up_to_one_is_marked(gap: float) -> None:
    ((start, end),) = marked_gaps(series_times(gap), 0.6 + gap, "position", REFUSED_GAP_SECONDS)

    assert (start, end) == pytest.approx((0.3, 0.3 + gap))


def test_gap_above_one_second_is_refused() -> None:
    with pytest.raises(LapRefusedError, match="gap of 1.01 s") as raised:
        marked_gaps(series_times(1.01), 1.61, "car data", REFUSED_GAP_SECONDS)

    assert raised.value.code == "telemetry_gap"


def test_gap_outside_the_lap_is_not_looked_at() -> None:
    before_and_after = np.concatenate(([-5.0, -3.0, -0.2], np.arange(0.0, 60.01, 0.4), [60.2, 63.0]))

    assert marked_gaps(before_and_after, 60.0, "car data", REFUSED_GAP_SECONDS) == []


@pytest.mark.parametrize(
    ("channel", "rows", "first"),
    [("car_data", car_data_rows, FIRST_SAMPLE), ("location", location_rows, FIRST_SAMPLE + 0.1)],
)
def test_gap_in_either_channel_is_marked_on_the_samples_inside_it(
    channel: str, rows: Any, first: float, data_dir: Path
) -> None:
    lap = load(data_dir, **{channel: rows(times_with_gap(first, GAP_START, 0.9))})

    ((start, end),) = lap.gap_distances
    resampled = lap.resampled(10.0)
    assert end - start == pytest.approx(0.9 * 62.0, abs=25.0)
    assert resampled.interpolated.any()
    assert resampled.distance[resampled.interpolated].min() > start
    assert resampled.distance[resampled.interpolated].max() < end


@pytest.mark.parametrize(
    ("channel", "rows", "first"),
    [("car_data", car_data_rows, FIRST_SAMPLE), ("location", location_rows, FIRST_SAMPLE + 0.1)],
)
def test_lap_with_a_gap_above_one_second_in_either_channel_is_refused(
    channel: str, rows: Any, first: float, data_dir: Path
) -> None:
    with pytest.raises(LapRefusedError) as raised:
        load(data_dir, **{channel: rows(times_with_gap(first, GAP_START, 1.2))})

    assert raised.value.code == "telemetry_gap"


def test_samples_that_start_after_the_lap_started_are_refused(data_dir: Path) -> None:
    with pytest.raises(LapRefusedError) as raised:
        load(data_dir, car_data=car_data_rows(sample_times(0.5)))

    assert raised.value.code == "lap_not_covered"


def test_position_that_does_not_advance_is_refused_and_counted(data_dir: Path) -> None:
    rows = location_rows()
    rows[100] = rows[100] | {"x": rows[99]["x"], "y": rows[99]["y"]}

    with pytest.raises(LapRefusedError, match="1 position samples do not advance") as raised:
        load(data_dir, location=rows)

    assert raised.value.code == "distance_not_increasing"


def test_lap_other_than_the_expected_one_is_refused_when_loading(data_dir: Path) -> None:
    session = SyntheticSession()
    session.laps.append(lap_row(9, 77, LAP_TIME - 1))
    store_session(data_dir, session)

    with pytest.raises(SelectionError, match="lap 9"):
        load_reference_lap(data_dir, EVENT)


def test_data_that_was_not_fetched_is_reported_with_the_command_to_run(data_dir: Path) -> None:
    with pytest.raises(LapRefusedError, match="data fetch") as raised:
        load_reference_lap(data_dir, EVENT)

    assert raised.value.code == "missing_data"


def test_air_of_the_session_is_the_median_of_the_readings(data_dir: Path) -> None:
    weather = [weather_row(900.0, 10.0), weather_row(910.0, 20.0, 60), weather_row(950.0, 22.0, 120)]

    lap = load(data_dir, weather=weather)

    assert (lap.air_pressure, lap.air_temperature) == pytest.approx((91000.0, 293.15))
