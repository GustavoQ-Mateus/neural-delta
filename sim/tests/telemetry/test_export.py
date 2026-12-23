import json
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from jsonschema import Draft202012Validator, FormatChecker

from neural_delta.telemetry.export import ExportError, track_lap_document, write_document
from neural_delta.telemetry.reference_lap import ReferenceLap

SCHEMA_PATH = Path(__file__).parents[3] / "docs" / "contratos" / "track-lap.schema.json"
GENERATED_AT = datetime(2026, 12, 23, 9, 30, tzinfo=timezone(timedelta(hours=-3)))


def export(lap: ReferenceLap) -> dict[str, Any]:
    return track_lap_document(lap, data_manifest_sha256="0" * 64, generator_commit="1" * 40, generated_at=GENERATED_AT)


def test_document_follows_the_contract(reference: ReferenceLap) -> None:
    document = export(reference)

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema, format_checker=FormatChecker()).validate(document)  # pyright: ignore[reportUnknownMemberType]
    assert document["provenance"]["generated_at"] == "2026-12-23T12:30:00Z"
    assert [credit["name"] for credit in document["credits"]][-1] == "OpenF1"


def test_centerline_distance_has_one_value_per_point_increasing_from_zero_below_the_length(
    reference: ReferenceLap,
) -> None:
    track = export(reference)["track"]

    distance = np.array(track["centerline_distance"])
    assert len(distance) == len(track["centerline"]) == len(track["left_boundary"]) == len(track["right_boundary"])
    assert distance[0] == 0
    assert (np.diff(distance) > 0).all()
    assert distance[-1] < track["length"]


def test_samples_are_sorted_by_distance_with_a_step_of_at_most_ten_meters(reference: ReferenceLap) -> None:
    samples = export(reference)["lap"]["samples"]

    distance = np.array([sample["distance"] for sample in samples])
    assert (np.diff(distance) > 0).all()
    assert np.diff(distance).max() <= 10.001
    assert max(sample["speed"] for sample in samples) == pytest.approx(80.0, abs=0.3)


def test_document_carries_no_identity_and_no_position_of_the_driver(reference: ReferenceLap) -> None:
    text = json.dumps(export(reference)).lower()

    for word in ("driver", "number", "acronym", "team", '"x"', "location"):
        assert word not in text


def test_written_file_is_the_document(reference: ReferenceLap, tmp_path: Path) -> None:
    output = tmp_path / "web" / "lap.json"
    document = export(reference)

    size = write_document(document, output)

    assert json.loads(output.read_bytes()) == document
    assert size == output.stat().st_size < 1_000_000
    assert list(output.parent.iterdir()) == [output]


def test_document_of_one_megabyte_or_more_is_not_written(tmp_path: Path) -> None:
    output = tmp_path / "lap.json"

    with pytest.raises(ExportError, match="bytes"):
        write_document({"filler": "a" * 1_000_000}, output)

    assert not output.exists()
