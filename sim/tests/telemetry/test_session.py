import json
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator, FormatChecker
from telemetry_cases import (
    DRIVER_NUMBER,
    EVENT,
    LAP_NUMBER,
    LAP_TIME,
    RIVAL_LAP_TIME,
    RIVAL_NUMBER,
    SyntheticSession,
    lap_row,
    race_control_row,
    stint_row,
    store_session,
    weather_row,
)

from neural_delta.telemetry.export import ExportError, session_laps_document, track_lap_document, write_document
from neural_delta.telemetry.reference_lap import load_reference_lap
from neural_delta.telemetry.session import load_session
from neural_delta.telemetry.sources import Event
from neural_delta.telemetry.timed_lap import LapRefusedError

SCHEMA_PATH = Path(__file__).parents[3] / "docs" / "contratos" / "session-laps.schema.json"
PROVENANCE: dict[str, Any] = {
    "data_manifest_sha256": "a" * 64,
    "generator_commit": "b" * 40,
    "generated_at": datetime(2026, 12, 23, tzinfo=UTC),
}


def export(data_dir: Path, event: Event = EVENT, **changes: Any) -> dict[str, Any]:
    store_session(data_dir, SyntheticSession(**changes))
    reference = load_reference_lap(data_dir, event)
    return session_laps_document(reference, load_session(data_dir, event, reference), **PROVENANCE)


def with_a_slow_third_car(**sectors: float) -> dict[str, Any]:
    base = SyntheticSession()
    return {
        "laps": [*base.laps, lap_row(2, 55, LAP_TIME + 9, **sectors)],
        "stints": [*base.stints, stint_row(55, "HARD")],
    }


def test_document_follows_the_contract(data_dir: Path) -> None:
    document = export(data_dir)

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(document)  # pyright: ignore[reportUnknownMemberType]


def test_document_carries_no_name_number_or_team_of_a_driver(data_dir: Path) -> None:
    text = json.dumps(export(data_dir)).lower()

    for word in ("driver_number", "acronym", "team", "full_name", "(syn)", '"x"', '"y"'):
        assert word not in text


def test_drivers_are_named_by_letter_in_the_order_of_the_lap_time(data_dir: Path) -> None:
    document = export(data_dir)

    laps = [(driver["id"], driver["lap"]["number"], driver["lap"]["lap_time"]) for driver in document["drivers"]]
    assert laps == [("A", LAP_NUMBER, LAP_TIME), ("B", 5, RIVAL_LAP_TIME)]


def test_reference_driver_has_the_samples_of_the_lap_file_with_the_time_added(data_dir: Path) -> None:
    store_session(data_dir, SyntheticSession())
    reference = load_reference_lap(data_dir, EVENT)

    lap = track_lap_document(reference, **PROVENANCE)
    session = session_laps_document(reference, load_session(data_dir, EVENT, reference), **PROVENANCE)

    samples = [dict(sample) for sample in session["drivers"][0]["lap"]["samples"]]
    for sample in samples:
        del sample["time"]
    assert samples == lap["lap"]["samples"]
    assert session["provenance"] == lap["provenance"]


def test_every_driver_is_sampled_at_the_same_distances_with_time_increasing_from_zero(data_dir: Path) -> None:
    reference, rival = (driver["lap"]["samples"] for driver in export(data_dir)["drivers"])

    assert [sample["distance"] for sample in reference] == [sample["distance"] for sample in rival]
    for samples in (reference, rival):
        times = [sample["time"] for sample in samples]
        assert times[0] == 0
        assert all(later > earlier for earlier, later in zip(times[:-1], times[1:], strict=True))


def test_best_sector_counts_a_car_that_is_not_exported(data_dir: Path) -> None:
    document = export(data_dir, replace(EVENT, compared_cars=2), **with_a_slow_third_car(duration_sector_2=1.5))

    assert len(document["drivers"]) == 2
    assert document["session"]["best_sector_times"][1] == 1.5


def test_best_sector_ignores_a_deleted_lap_and_keeps_a_lap_without_a_total_time(data_dir: Path) -> None:
    base = SyntheticSession()
    changes = with_a_slow_third_car(duration_sector_1=1.0)
    changes["laps"] = [*changes["laps"], lap_row(3, 55, None, duration_sector_3=2.5)]
    changes["race_control"] = [*base.race_control, race_control_row("CAR 55 (SYN) LAP DELETED - TRACK LIMITS LAP 2")]

    first, _, third = export(data_dir, **changes)["session"]["best_sector_times"]

    assert first == round(LAP_TIME / 3, 3)
    assert third == 2.5


def test_stints_of_each_driver_are_in_order_with_the_tyre_age_at_the_end(data_dir: Path) -> None:
    stints = [
        stint_row(DRIVER_NUMBER, "SOFT", 3, 10) | {"tyre_age_at_start": 2},
        stint_row(DRIVER_NUMBER, "HARD", 1, 2),
        stint_row(RIVAL_NUMBER, "MEDIUM", 1, 30),
    ]

    reference, rival = export(data_dir, stints=stints)["drivers"]

    assert reference["stints"] == [
        {"compound": "HARD", "first_lap": 1, "last_lap": 2, "tyre_age_at_end": 2},
        {"compound": "SOFT", "first_lap": 3, "last_lap": 10, "tyre_age_at_end": 10},
    ]
    assert rival["stints"] == [{"compound": "MEDIUM", "first_lap": 1, "last_lap": 30, "tyre_age_at_end": 30}]


@pytest.mark.parametrize("change", [{"tyre_age_at_start": None}, {"compound": "UNKNOWN"}])
def test_stint_without_a_known_tyre_refuses_the_session_without_naming_the_car(
    data_dir: Path,
    change: dict[str, Any],
) -> None:
    stints = [
        stint_row(DRIVER_NUMBER, "SOFT"),
        stint_row(RIVAL_NUMBER, "MEDIUM"),
        stint_row(RIVAL_NUMBER, "SOFT", 31, 33) | change,
    ]

    with pytest.raises(LapRefusedError, match="lap B") as raised:
        export(data_dir, stints=stints)

    assert str(RIVAL_NUMBER) not in str(raised.value)


def test_weather_is_the_median_of_the_session_in_the_units_of_the_contract(data_dir: Path) -> None:
    rows = [weather_row(), weather_row(seconds=60), weather_row(seconds=120) | {"track_temperature": 60.0}]

    weather = export(data_dir, weather=rows)["session"]["weather"]

    assert weather == {"air_temperature": 293.15, "track_temperature": 308.15, "humidity": 0.85, "wind_speed": 2.0}


def test_weather_reading_without_a_value_is_left_out_of_its_median(data_dir: Path) -> None:
    rows = [weather_row() | {"wind_speed": None, "humidity": None}, weather_row(seconds=60)]

    weather = export(data_dir, weather=rows)["session"]["weather"]

    assert (weather["wind_speed"], weather["humidity"]) == (2.0, 0.85)


@pytest.mark.parametrize("field", ["track_temperature", "humidity", "wind_speed"])
def test_weather_value_missing_in_every_reading_refuses_the_session_and_keeps_the_lap(
    data_dir: Path,
    field: str,
) -> None:
    store_session(data_dir, SyntheticSession(weather=[weather_row() | {field: None}]))
    reference = load_reference_lap(data_dir, EVENT)

    with pytest.raises(LapRefusedError, match=f"no reading of {field}"):
        load_session(data_dir, EVENT, reference)


def test_session_with_only_one_car_is_refused(data_dir: Path) -> None:
    with pytest.raises(LapRefusedError, match="no other car"):
        export(data_dir, replace(EVENT, compared_cars=1))


def test_document_at_or_above_the_size_limit_is_not_written(data_dir: Path, tmp_path: Path) -> None:
    with pytest.raises(ExportError, match="under 100"):
        write_document(export(data_dir), tmp_path / "session.json", 100)

    assert not (tmp_path / "session.json").exists()
