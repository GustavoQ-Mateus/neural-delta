import hashlib
import json
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated, Final, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, ValidationError, field_validator, model_validator

MANIFEST_FILE_NAME = "manifest.json"
SCHEMA_VERSION: Final = "1.0.0"
RELATIVE_POSIX_PATH_PATTERN = r"^(?!/)(?!.*(^|/)\.\.(/|$))[^\\]+$"
NON_CANONICAL_PATH_SEGMENTS = frozenset({"", "."})
UTC_TIMESTAMP_FORMAT = "%Y-%m-%dT%H:%M:%SZ"
FIRST_CHAMPIONSHIP_SEASON = 1950

NonEmptyText = Annotated[str, Field(min_length=1)]


class ManifestEntry(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True, regex_engine="python-re")

    path: Annotated[str, Field(min_length=1, pattern=RELATIVE_POSIX_PATH_PATTERN)]
    source: NonEmptyText
    url: Annotated[str, Field(pattern=r"^https?://")]
    downloaded_at: str
    license: NonEmptyText
    sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    season: Annotated[int, Field(ge=FIRST_CHAMPIONSHIP_SEASON)] | None = None
    event: NonEmptyText | None = None
    session: NonEmptyText | None = None

    @field_validator("path")
    @classmethod
    def require_canonical_path(cls, path: str) -> str:
        if any(segment in NON_CANONICAL_PATH_SEGMENTS for segment in path.split("/")):
            raise ValueError("path must not have empty or '.' segments")
        return path

    @field_validator("downloaded_at")
    @classmethod
    def require_utc_timestamp(cls, downloaded_at: str) -> str:
        parsed = datetime.strptime(downloaded_at, UTC_TIMESTAMP_FORMAT)
        if parsed.strftime(UTC_TIMESTAMP_FORMAT) != downloaded_at:
            raise ValueError("downloaded_at must be written as YYYY-MM-DDTHH:MM:SSZ")
        return downloaded_at

    @field_validator("season", "event", "session", mode="before")
    @classmethod
    def refuse_explicit_null(cls, value: object) -> object:
        if value is None:
            raise ValueError("optional field must be absent instead of null")
        return value


class DataManifest(BaseModel):
    model_config = ConfigDict(frozen=True, extra="forbid", strict=True)

    schema_version: Literal["1.0.0"]
    files: tuple[ManifestEntry, ...]

    @model_validator(mode="after")
    def require_unique_paths(self) -> Self:
        if len({entry.path for entry in self.files}) != len(self.files):
            raise ValueError("path must be unique in the manifest")
        return self


class InvalidManifestError(Exception):
    def __init__(self, problems: tuple[str, ...]) -> None:
        super().__init__(f"invalid data manifest: {'; '.join(problems)}")
        self.problems = problems


def load_manifest(data_dir: Path) -> DataManifest:
    manifest_path = data_dir / MANIFEST_FILE_NAME
    if not manifest_path.exists():
        return DataManifest(schema_version=SCHEMA_VERSION, files=())
    try:
        return DataManifest.model_validate_json(manifest_path.read_bytes())
    except ValidationError as error:
        raise InvalidManifestError(_describe_problems(error)) from None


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
    season: int | None = None,
    event: str | None = None,
    session: str | None = None,
) -> ManifestEntry:
    if downloaded_at.tzinfo is None:
        raise ValueError("downloaded_at must be timezone aware")
    with file_path.open("rb") as file:
        digest = hashlib.file_digest(file, "sha256").hexdigest()
    occasion = {"season": season, "event": event, "session": session}
    entry = ManifestEntry.model_validate(
        {
            "path": file_path.resolve().relative_to(data_dir.resolve()).as_posix(),
            "source": source,
            "url": url,
            "downloaded_at": downloaded_at.astimezone(UTC).strftime(UTC_TIMESTAMP_FORMAT),
            "license": license_name,
            "sha256": digest,
            **{name: value for name, value in occasion.items() if value is not None},
        }
    )
    other_entries = tuple(existing for existing in load_manifest(data_dir).files if existing.path != entry.path)
    manifest = DataManifest(schema_version=SCHEMA_VERSION, files=(*other_entries, entry))
    (data_dir / MANIFEST_FILE_NAME).write_bytes(canonical_bytes(manifest))
    return entry


def _describe_problems(error: ValidationError) -> tuple[str, ...]:
    return tuple(
        f"{'.'.join(str(part) for part in detail['loc']) or MANIFEST_FILE_NAME}: {detail['msg']}"
        for detail in error.errors()
    )
