import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

MANIFEST_FILE_NAME = "manifest.json"
SCHEMA_VERSION = "1.0.0"
RELATIVE_POSIX_PATH_PATTERN = r"^(?!/)(?!.*(^|/)\.\.(/|$))[^\\]+$"
UTC_TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
FIRST_CHAMPIONSHIP_SEASON = 1950

NonEmptyText = Annotated[str, Field(min_length=1)]


class ManifestEntry(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", regex_engine="python-re")

    path: Annotated[str, Field(min_length=1, pattern=RELATIVE_POSIX_PATH_PATTERN)]
    source: NonEmptyText
    url: Annotated[str, Field(pattern=r"^https?://")]
    downloaded_at: Annotated[str, Field(pattern=r"Z$")]
    license: NonEmptyText
    sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    season: Annotated[int, Field(ge=FIRST_CHAMPIONSHIP_SEASON)] | None = None
    event: NonEmptyText | None = None
    session: NonEmptyText | None = None


class DataManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid")

    schema_version: Literal["1.0.0"] = SCHEMA_VERSION
    files: tuple[ManifestEntry, ...] = ()


def load_manifest(data_dir: Path) -> DataManifest:
    manifest_path = data_dir / MANIFEST_FILE_NAME
    if not manifest_path.exists():
        return DataManifest()
    return DataManifest.model_validate_json(manifest_path.read_bytes())


def canonical_bytes(manifest: DataManifest) -> bytes:
    document = manifest.model_dump(mode="json", exclude_none=True)
    document["files"] = sorted(document["files"], key=lambda entry: entry["path"])
    return json.dumps(document, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def manifest_sha256(data_dir: Path) -> str:
    return hashlib.sha256(canonical_bytes(load_manifest(data_dir))).hexdigest()


def add_file(
    data_dir: Path,
    file_path: Path,
    *,
    source: str,
    url: str,
    license_name: str,
    downloaded_at: datetime,
) -> ManifestEntry:
    if downloaded_at.tzinfo is None:
        raise ValueError("downloaded_at must be timezone aware")
    with file_path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    entry = ManifestEntry(
        path=file_path.resolve().relative_to(data_dir.resolve()).as_posix(),
        source=source,
        url=url,
        downloaded_at=downloaded_at.astimezone(UTC).strftime(UTC_TIMESTAMP_FORMAT),
        license=license_name,
        sha256=digest,
    )
    other_entries = tuple(existing for existing in load_manifest(data_dir).files if existing.path != entry.path)
    manifest = DataManifest(files=(*other_entries, entry))
    (data_dir / MANIFEST_FILE_NAME).write_bytes(canonical_bytes(manifest))
    return entry
