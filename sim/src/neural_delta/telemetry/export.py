import json
import os
import tempfile
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import numpy as np

from neural_delta.telemetry.reference_lap import ReferenceLap
from neural_delta.track.track import FloatArray

SCHEMA_VERSION = "1.0.0"
TRACK_ID = "interlagos"
MAXIMUM_SAMPLE_STEP_METERS = 10.0
MAXIMUM_FILE_BYTES = 1_000_000
DECIMALS = 3
TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"


@dataclass(frozen=True, slots=True)
class Credit:
    name: str
    url: str
    license: str


CREDITS = (
    Credit(
        name="racetrack-database, TU Munich", url="https://github.com/TUMFTM/racetrack-database", license="LGPL-3.0"
    ),
    Credit(name="OpenStreetMap contributors", url="https://www.openstreetmap.org/copyright", license="ODbL-1.0"),
    Credit(name="OpenF1", url="https://openf1.org/", license="CC-BY-NC-SA-4.0"),
)


class ExportError(Exception):
    def __init__(self, reason: str) -> None:
        super().__init__(f"track export refused: {reason}")
        self.reason = reason


def track_lap_document(
    lap: ReferenceLap,
    *,
    data_manifest_sha256: str,
    generator_commit: str,
    generated_at: datetime,
) -> dict[str, Any]:
    distance = np.round(lap.track.distance, DECIMALS)
    length = round(lap.track.length, DECIMALS)
    if distance[0] != 0 or (np.diff(distance) <= 0).any() or distance[-1] >= length:
        raise ExportError("the centerline distance must start at zero, increase and stay below the length")
    samples = lap.resampled(MAXIMUM_SAMPLE_STEP_METERS)
    return {
        "schema_version": SCHEMA_VERSION,
        "provenance": {
            "data_manifest_sha256": data_manifest_sha256,
            "generator_git_commit": generator_commit,
            "generated_at": generated_at.astimezone(UTC).strftime(TIMESTAMP_FORMAT),
        },
        "credits": [{"name": credit.name, "url": credit.url, "license": credit.license} for credit in CREDITS],
        "track": {
            "id": TRACK_ID,
            "length": length,
            "centerline": _rounded(lap.track.centerline),
            "centerline_distance": distance.tolist(),
            "left_boundary": _rounded(lap.track.left_boundary),
            "right_boundary": _rounded(lap.track.right_boundary),
            "minimum_curvature_line": _rounded(lap.minimum_curvature_line),
        },
        "lap": {
            "season": lap.season,
            "date": lap.local_date.isoformat(),
            "session": lap.session,
            "compound": lap.compound,
            "lap_time": lap.lap_time,
            "sector_times": list(lap.sector_times),
            "samples": [
                {
                    "distance": distance_value,
                    "speed": speed,
                    "throttle": throttle,
                    "brake": brake,
                    "gear": gear,
                    "interpolated": interpolated,
                }
                for distance_value, speed, throttle, brake, gear, interpolated in zip(
                    _values(samples.distance),
                    _values(samples.speed),
                    _values(samples.throttle),
                    samples.brake.tolist(),
                    samples.gear.tolist(),
                    samples.interpolated.tolist(),
                    strict=True,
                )
            ],
        },
    }


def write_document(document: dict[str, Any], output: Path) -> int:
    content = json.dumps(document, separators=(",", ":"), ensure_ascii=False, allow_nan=False).encode("utf-8")
    if len(content) >= MAXIMUM_FILE_BYTES:
        raise ExportError(
            f"the file would have {len(content)} bytes, and the contract keeps it under {MAXIMUM_FILE_BYTES}"
        )
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=output.parent, delete=False) as partial:
        partial.write(content)
    try:
        os.replace(partial.name, output)
    finally:
        Path(partial.name).unlink(missing_ok=True)
    return len(content)


def _values(array: FloatArray) -> Sequence[float]:
    return np.round(array, DECIMALS).tolist()


def _rounded(points: FloatArray) -> list[list[float]]:
    return np.round(points, DECIMALS).tolist()
