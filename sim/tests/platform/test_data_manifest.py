import hashlib
import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from neural_delta.platform.data_manifest import add_file, manifest_sha256

SCHEMA_PATH = Path(__file__).parents[3] / "docs" / "contratos" / "data-manifest.schema.json"
EMPTY_MANIFEST = b'{"files":[],"schema_version":"1.0.0"}'
DOWNLOADED_AT = datetime(2026, 12, 8, 9, 30, tzinfo=timezone(timedelta(hours=-3)))


def add_synthetic_file(data_dir: Path, name: str, content: bytes, source: str = "synthetic") -> None:
    file_path = data_dir / name
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_bytes(content)
    add_file(
        data_dir,
        file_path,
        source=source,
        url=f"https://example.invalid/{name}",
        license_name="CC0-1.0",
        downloaded_at=DOWNLOADED_AT,
    )


def read_manifest(data_dir: Path) -> dict[str, Any]:
    return json.loads((data_dir / "manifest.json").read_bytes())


def validate_against_contract(document: dict[str, Any]) -> None:
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    Draft202012Validator(schema).validate(document)  # pyright: ignore[reportUnknownMemberType]


def test_added_file_is_recorded_with_origin_and_hash_and_matches_the_contract(data_dir: Path) -> None:
    add_synthetic_file(data_dir, "tracks/synthetic.csv", b"x,y\n0,0\n")

    document = read_manifest(data_dir)

    validate_against_contract(document)
    assert document["files"] == [
        {
            "path": "tracks/synthetic.csv",
            "source": "synthetic",
            "url": "https://example.invalid/tracks/synthetic.csv",
            "downloaded_at": "2026-12-08T12:30:00Z",
            "license": "CC0-1.0",
            "sha256": hashlib.sha256(b"x,y\n0,0\n").hexdigest(),
        }
    ]
    assert datetime.fromisoformat(document["files"][0]["downloaded_at"]) == DOWNLOADED_AT.astimezone(UTC)


def test_repeated_path_replaces_the_entry(data_dir: Path) -> None:
    add_synthetic_file(data_dir, "lap.csv", b"first")

    add_synthetic_file(data_dir, "lap.csv", b"second")

    (entry,) = read_manifest(data_dir)["files"]
    assert entry["sha256"] == hashlib.sha256(b"second").hexdigest()


def test_absent_manifest_hashes_as_the_empty_manifest_without_writing_it(data_dir: Path) -> None:
    digest = manifest_sha256(data_dir)

    assert digest == hashlib.sha256(EMPTY_MANIFEST).hexdigest()
    assert not data_dir.exists()


def test_hash_does_not_depend_on_layout_or_entry_order(data_dir: Path) -> None:
    add_synthetic_file(data_dir, "b.csv", b"b", source="São Paulo")
    add_synthetic_file(data_dir, "a.csv", b"a")
    canonical_digest = manifest_sha256(data_dir)
    document = read_manifest(data_dir)
    document["files"].reverse()
    (data_dir / "manifest.json").write_text(json.dumps(document, indent=4), encoding="utf-8")

    reordered_digest = manifest_sha256(data_dir)

    expected = {"files": sorted(document["files"], key=lambda entry: entry["path"]), "schema_version": "1.0.0"}
    expected_bytes = json.dumps(expected, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
    assert reordered_digest == canonical_digest == hashlib.sha256(expected_bytes).hexdigest()


def test_file_outside_the_data_directory_is_refused(tmp_path: Path, data_dir: Path) -> None:
    data_dir.mkdir()
    outside = tmp_path / "outside.csv"
    outside.write_bytes(b"x")

    with pytest.raises(ValueError):
        add_file(
            data_dir,
            outside,
            source="synthetic",
            url="https://example.invalid/outside.csv",
            license_name="CC0-1.0",
            downloaded_at=DOWNLOADED_AT,
        )

    assert not (data_dir / "manifest.json").exists()


def test_download_time_without_time_zone_is_refused(data_dir: Path) -> None:
    data_dir.mkdir()
    file_path = data_dir / "lap.csv"
    file_path.write_bytes(b"x")

    with pytest.raises(ValueError, match="timezone"):
        add_file(
            data_dir,
            file_path,
            source="synthetic",
            url="https://example.invalid/lap.csv",
            license_name="CC0-1.0",
            downloaded_at=datetime(2026, 12, 8, 9, 30),
        )
