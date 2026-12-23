import hashlib
import os
import tempfile
from collections.abc import Callable
from dataclasses import astuple, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from urllib.parse import quote

import structlog

from neural_delta.platform.data_manifest import ManifestEntry, add_file, load_manifest
from neural_delta.telemetry.download import Downloader, DownloadError
from neural_delta.telemetry.openf1 import (
    CarDataRow,
    LapRow,
    LocationRow,
    MalformedDataError,
    RaceControlRow,
    Row,
    StintRow,
    WeatherRow,
    is_empty_result,
    parse_rows,
)
from neural_delta.telemetry.racetrack import read_line, read_track
from neural_delta.telemetry.selection import SelectedLap, SelectionError, select_reference_lap
from neural_delta.telemetry.sources import (
    OPENF1_SOURCE,
    RACETRACK_SOURCE,
    DataSource,
    Endpoints,
    Event,
    session_files,
    track_files,
)

WINDOW_PADDING = timedelta(seconds=5)

logger: structlog.typing.FilteringBoundLogger = structlog.get_logger()


class AlteredFileError(Exception):
    def __init__(self, path: Path) -> None:
        super().__init__(f"{path} differs from the hash in the manifest, restore it or download again with --force")
        self.path = path


@dataclass(frozen=True, slots=True)
class _Fetch:
    data_dir: Path
    event: Event
    downloader: Downloader
    present: frozenset[str]

    def file(
        self,
        path: str,
        url: Callable[[], str],
        source: DataSource,
        check: Callable[[bytes], object],
    ) -> None:
        if path in self.present:
            logger.info("file_kept", file=path)
            return
        content = self.downloader.get(address := url(), file=path)
        try:
            if source is OPENF1_SOURCE and is_empty_result(content):
                raise DownloadError("no_results", path)
            check(content)
        except MalformedDataError as error:
            raise DownloadError("malformed_response", path, str(error)) from None
        entry = self._store(path, content, address, source)
        logger.info("file_downloaded", file=path, source=source.name, bytes=len(content), sha256=entry.sha256)

    def read(self, path: str) -> bytes:
        return (self.data_dir / path).read_bytes()

    def _store(self, path: str, content: bytes, url: str, source: DataSource) -> ManifestEntry:
        target = self.data_dir / path
        target.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as partial:
            partial.write(content)
        try:
            os.replace(partial.name, target)
        finally:
            Path(partial.name).unlink(missing_ok=True)
        belongs = source is OPENF1_SOURCE
        try:
            return add_file(
                self.data_dir,
                target,
                source=source.name,
                url=url,
                license_name=source.license,
                downloaded_at=datetime.now(UTC),
                season=self.event.season if belongs else None,
                event=self.event.name if belongs else None,
                session=self.event.session if belongs else None,
            )
        except Exception:
            target.unlink(missing_ok=True)
            raise


def fetch_event(
    data_dir: Path,
    event: Event,
    *,
    endpoints: Endpoints,
    downloader: Downloader,
    force: bool = False,
) -> None:
    track, session = track_files(event), session_files(event)
    present: frozenset[str] = frozenset() if force else _verified(data_dir, (*astuple(track), *astuple(session)))
    fetch = _Fetch(data_dir=data_dir, event=event, downloader=downloader, present=present)

    fetch.file(
        track.centerline,
        lambda: f"{endpoints.racetrack}/tracks/{event.track_file}",
        RACETRACK_SOURCE,
        read_track,
    )
    fetch.file(
        track.raceline,
        lambda: f"{endpoints.racetrack}/racelines/{event.track_file}",
        RACETRACK_SOURCE,
        read_line,
    )
    for path, endpoint, model in (
        (session.laps, "laps", LapRow),
        (session.stints, "stints", StintRow),
        (session.weather, "weather", WeatherRow),
        (session.race_control, "race_control", RaceControlRow),
    ):
        fetch.file(path, _session_url(endpoints, event, endpoint), OPENF1_SOURCE, _rows_of(model))

    selected: SelectedLap | None = None

    def lap() -> SelectedLap:
        nonlocal selected
        selected = selected or _reference_lap(fetch)
        return selected

    for path, endpoint, model in (
        (session.car_data, "car_data", CarDataRow),
        (session.location, "location", LocationRow),
    ):
        fetch.file(path, _lap_url(endpoints, event, endpoint, lap), OPENF1_SOURCE, _rows_of(model))


def _verified(data_dir: Path, paths: tuple[str, ...]) -> frozenset[str]:
    entries = {entry.path: entry for entry in load_manifest(data_dir).files}
    verified: set[str] = set()
    for path in paths:
        target = data_dir / path
        if path not in entries or not target.exists():
            continue
        if hashlib.sha256(target.read_bytes()).hexdigest() != entries[path].sha256:
            raise AlteredFileError(target)
        verified.add(path)
    return frozenset(verified)


def _reference_lap(fetch: _Fetch) -> SelectedLap:
    session = session_files(fetch.event)
    lap = select_reference_lap(
        parse_rows(LapRow, fetch.read(session.laps)),
        parse_rows(StintRow, fetch.read(session.stints)),
        parse_rows(RaceControlRow, fetch.read(session.race_control)),
    )
    if (lap.lap_number, lap.duration) != (fetch.event.expected_lap_number, fetch.event.expected_lap_time):
        raise SelectionError(
            f"the data now points to lap {lap.lap_number} of {lap.duration} s, "
            f"and not to lap {fetch.event.expected_lap_number} of {fetch.event.expected_lap_time} s"
        )
    return lap


def _rows_of(model: type[Row]) -> Callable[[bytes], object]:
    return lambda content: parse_rows(model, content)


def _session_url(endpoints: Endpoints, event: Event, endpoint: str) -> Callable[[], str]:
    return lambda: f"{endpoints.openf1}/{endpoint}?session_key={event.session_key}"


def _lap_url(endpoints: Endpoints, event: Event, endpoint: str, lap: Callable[[], SelectedLap]) -> Callable[[], str]:
    def url() -> str:
        chosen = lap()
        first = chosen.start - WINDOW_PADDING
        last = chosen.start + timedelta(seconds=chosen.duration) + WINDOW_PADDING
        return (
            f"{_session_url(endpoints, event, endpoint)()}&driver_number={chosen.driver_number}"
            f"&date%3E={quote(first.isoformat(), safe='')}&date%3C={quote(last.isoformat(), safe='')}"
        )

    return url
