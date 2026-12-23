import hashlib
import json
from datetime import UTC, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from neural_delta.platform.data_manifest import InvalidManifestError, add_file, manifest_sha256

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


def test_season_event_and_session_are_recorded_only_when_they_apply(data_dir: Path) -> None:
    add_synthetic_file(data_dir, "track.csv", b"track")
    lap_path = data_dir / "lap.csv"
    lap_path.write_bytes(b"lap")

    add_file(
        data_dir,
        lap_path,
        source="synthetic",
        url="https://example.invalid/lap.csv",
        license_name="CC0-1.0",
        downloaded_at=DOWNLOADED_AT,
        season=2026,
        event="synthetic",
        session="race",
    )

    document = read_manifest(data_dir)
    validate_against_contract(document)
    entries = {entry["path"]: entry for entry in document["files"]}
    assert (entries["lap.csv"]["season"], entries["lap.csv"]["event"], entries["lap.csv"]["session"]) == (
        2026,
        "synthetic",
        "race",
    )
    assert not {"season", "event", "session"} & entries["track.csv"].keys()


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


def synthetic_entry(**changes: object) -> dict[str, object]:
    entry: dict[str, object] = {
        "path": "lap.csv",
        "source": "synthetic",
        "url": "https://example.invalid/lap.csv",
        "downloaded_at": "2026-12-08T12:30:00Z",
        "license": "CC0-1.0",
        "sha256": "0" * 64,
    }
    return entry | changes


def manifest_with(*entries: dict[str, object]) -> dict[str, object]:
    return {"schema_version": "1.0.0", "files": list(entries)}


def write_manifest(data_dir: Path, document: dict[str, object]) -> None:
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "manifest.json").write_text(json.dumps(document), encoding="utf-8")


REFUSED_MANIFESTS: dict[str, dict[str, object]] = {
    "empty object": {},
    "without files": {"schema_version": "1.0.0"},
    "without schema version": {"files": []},
    "repeated path": manifest_with(synthetic_entry(), synthetic_entry(sha256="1" * 64)),
    "path starting with dot": manifest_with(synthetic_entry(path="./lap.csv")),
    "path with dot segment": manifest_with(synthetic_entry(path="tracks/./lap.csv")),
    "path with double slash": manifest_with(synthetic_entry(path="tracks//lap.csv")),
    "path ending with slash": manifest_with(synthetic_entry(path="tracks/")),
    "path of the data directory": manifest_with(synthetic_entry(path=".")),
    "time that is not a date": manifest_with(synthetic_entry(downloaded_at="garbageZ")),
    "time with impossible month": manifest_with(synthetic_entry(downloaded_at="2026-13-08T12:30:00Z")),
    "time without zero padding": manifest_with(synthetic_entry(downloaded_at="2026-1-8T1:2:3Z")),
    "season as text": manifest_with(synthetic_entry(season="2026")),
    "null optional field": manifest_with(synthetic_entry(event=None)),
}


@pytest.mark.parametrize("document", REFUSED_MANIFESTS.values(), ids=REFUSED_MANIFESTS.keys())
def test_manifest_that_is_not_canonical_is_refused(data_dir: Path, document: dict[str, object]) -> None:
    write_manifest(data_dir, document)

    with pytest.raises(InvalidManifestError):
        manifest_sha256(data_dir)


def test_two_manifests_with_the_same_entries_in_another_order_have_the_same_hash(tmp_path: Path) -> None:
    first = synthetic_entry(path="tracks/a.csv", season=2026, event="synthetic", session="race")
    second = synthetic_entry(path="tracks/b.csv")
    write_manifest(tmp_path / "one", manifest_with(first, second))
    write_manifest(tmp_path / "other", manifest_with(second, first))

    digests = {manifest_sha256(tmp_path / "one"), manifest_sha256(tmp_path / "other")}

    assert len(digests) == 1
