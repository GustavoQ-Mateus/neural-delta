import hashlib
import json
from collections.abc import Generator
from dataclasses import replace
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, unquote, urlsplit

import pytest
from fake_server import FakeServer, Reply, running_server
from jsonschema import Draft202012Validator
from telemetry_cases import (
    DRIVER_NUMBER,
    EVENT,
    LAP_TIME,
    RIVAL_NUMBER,
    SyntheticSession,
    as_json,
    lap_row,
    race_control_row,
    stint_row,
    weather_row,
)

from neural_delta.platform.config import LogLevel
from neural_delta.platform.logs import configure_logging
from neural_delta.telemetry.download import Downloader, DownloadError, DownloadPolicy
from neural_delta.telemetry.fetch import AlteredFileError, fetch_event
from neural_delta.telemetry.selection import SelectionError
from neural_delta.telemetry.sources import Endpoints, Event

SCHEMA_PATH = Path(__file__).parents[3] / "docs" / "contratos" / "data-manifest.schema.json"
SESSION_NAMES = ("laps", "stints", "weather", "race_control")
LAP_NAMES = ("car_data", "location", "car_data_rank_2", "location_rank_2")
NAMES = ("centerline", "raceline", *SESSION_NAMES, *LAP_NAMES)
RIVAL_KEYS = {"car_data_rank_2": f"car_data:{RIVAL_NUMBER}", "location_rank_2": f"location:{RIVAL_NUMBER}"}


@pytest.fixture
def server(monkeypatch: pytest.MonkeyPatch) -> Generator[FakeServer]:
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    with running_server() as running:
        serve_session(running, SyntheticSession())
        yield running


def serve_session(server: FakeServer, session: SyntheticSession) -> None:
    for name, content in session.files().items():
        server.serve(RIVAL_KEYS.get(name, name), Reply(body=content))


def lap_requests(server: FakeServer) -> list[tuple[str, str]]:
    queries = [(urlsplit(path), dict(parse_qsl(urlsplit(path).query))) for path in server.requests]
    return [
        (parts.path.rsplit("/", 1)[-1], query["driver_number"]) for parts, query in queries if "driver_number" in query
    ]


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0
        self.waits: list[float] = []

    def __call__(self) -> float:
        return self.now

    def sleep(self, seconds: float) -> None:
        self.waits.append(seconds)
        self.now += seconds


def policy_for(server: FakeServer, **changes: Any) -> DownloadPolicy:
    return replace(DownloadPolicy(allowed_origins=frozenset({server.url})), **changes)


def run_fetch(
    server: FakeServer,
    data_dir: Path,
    *,
    force: bool = False,
    clock: FakeClock | None = None,
    **changes: Any,
) -> None:
    run_fetch_of(EVENT, server, data_dir, force=force, clock=clock, **changes)


def run_fetch_of(
    event: Event,
    server: FakeServer,
    data_dir: Path,
    *,
    force: bool = False,
    clock: FakeClock | None = None,
    **changes: Any,
) -> None:
    clock = clock or FakeClock()
    fetch_event(
        data_dir,
        event,
        endpoints=Endpoints(racetrack=f"{server.url}/track", openf1=f"{server.url}/v1"),
        downloader=Downloader(policy_for(server, **changes), clock=clock, sleep=clock.sleep, jitter=lambda: 0.0),
        force=force,
    )


def manifest_entries(data_dir: Path) -> dict[str, dict[str, Any]]:
    document = json.loads((data_dir / "manifest.json").read_bytes())
    Draft202012Validator(json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))).validate(document)  # pyright: ignore[reportUnknownMemberType]
    return {Path(entry["path"]).stem: entry for entry in document["files"]}


def stored_files(data_dir: Path) -> set[str]:
    return {path.stem for path in (data_dir / "raw").rglob("*") if path.is_file()}


def test_every_file_is_stored_as_it_came_with_its_origin_in_the_manifest(server: FakeServer, data_dir: Path) -> None:
    served = SyntheticSession().files()

    run_fetch(server, data_dir)

    entries = manifest_entries(data_dir)
    assert set(entries) == set(NAMES) == stored_files(data_dir)
    for name, entry in entries.items():
        content = (data_dir / entry["path"]).read_bytes()
        assert content == served[name]
        assert entry["sha256"] == hashlib.sha256(content).hexdigest()
        assert entry["url"].startswith(server.url)
        assert entry["downloaded_at"].endswith("Z")
    for name in ("centerline", "raceline"):
        assert (entries[name]["source"], entries[name]["license"]) == ("racetrack-database", "LGPL-3.0")
        assert not {"season", "event", "session"} & entries[name].keys()
    for name in NAMES[2:]:
        assert (entries[name]["source"], entries[name]["license"]) == ("OpenF1", "CC-BY-NC-SA-4.0")
        assert (entries[name]["season"], entries[name]["event"], entries[name]["session"]) == (
            2026,
            "synthetic",
            "practice_2",
        )


def test_lap_is_requested_with_five_seconds_on_each_side(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)

    of_reference = next(path for path in server.requests if urlsplit(path).path == "/v1/car_data")
    query = dict(parse_qsl(urlsplit(of_reference).query))
    assert query["driver_number"] == str(DRIVER_NUMBER)
    assert query["date>"] == "2026-11-06T19:26:44.306000+00:00"
    assert unquote(of_reference).count("+00:00") == 2
    assert "%2B00" in of_reference
    assert set(server.user_agents) == {"data-fetch/1.0"}


def test_second_run_makes_no_request(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    manifest = (data_dir / "manifest.json").read_bytes()
    server.requests.clear()

    run_fetch(server, data_dir)

    assert server.requests == []
    assert (data_dir / "manifest.json").read_bytes() == manifest


def test_altered_file_is_refused_with_its_path_before_any_request(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    altered = data_dir / manifest_entries(data_dir)["weather"]["path"]
    altered.write_bytes(b"[]")
    server.requests.clear()

    with pytest.raises(AlteredFileError) as raised:
        run_fetch(server, data_dir)

    assert raised.value.path == altered
    assert str(altered) in str(raised.value)
    assert server.requests == []


def test_force_downloads_everything_again(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    altered = data_dir / manifest_entries(data_dir)["weather"]["path"]
    altered.write_bytes(b"[]")
    server.requests.clear()

    run_fetch(server, data_dir, force=True)

    assert len(server.requests) == len(NAMES)
    assert altered.read_bytes() == SyntheticSession().files()["weather"]


def test_missing_file_is_the_only_one_requested(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    (data_dir / manifest_entries(data_dir)["location"]["path"]).unlink()
    server.requests.clear()

    run_fetch(server, data_dir)

    assert [urlsplit(path).path for path in server.requests] == ["/v1/location"]


FAILURES: dict[str, tuple[Reply, str, int]] = {
    "timeout": (Reply(body=b"[]", delay_seconds=0.6), "timeout", 3),
    "too many requests": (Reply(status=429), "http_status", 3),
    "server error": (Reply(status=500), "http_status", 3),
    "client error": (Reply(status=400), "http_status", 1),
    "no results status": (Reply(status=404, body=b'{"detail":"No results found."}'), "no_results", 1),
    "no results list": (Reply(body=b"[]"), "no_results", 1),
    "empty body": (Reply(), "empty_response", 1),
    "declared too large": (Reply(body=b"[]", declared_length=10_000_000), "response_too_large", 1),
    "cut short": (Reply(body=b"[{", declared_length=200), "incomplete_response", 3),
    "not json": (Reply(body=b"<html></html>"), "malformed_response", 1),
    "missing field": (Reply(body=b'[{"date": "2026-11-06T19:00:00+00:00"}]'), "malformed_response", 1),
    "value out of range": (
        Reply(body=as_json([weather_row(pressure=12)])),
        "malformed_response",
        1,
    ),
    "redirect to another host": (
        Reply(status=302, headers=(("Location", "http://192.0.2.1/weather"),)),
        "redirect_refused",
        1,
    ),
}


@pytest.mark.parametrize(("reply", "code", "attempts"), FAILURES.values(), ids=FAILURES.keys())
def test_failed_download_leaves_no_file_and_no_manifest_entry(
    server: FakeServer,
    data_dir: Path,
    reply: Reply,
    code: str,
    attempts: int,
) -> None:
    server.serve("weather", reply)
    patience: dict[str, Any] = {"timeout_seconds": 0.3} if code == "timeout" else {}

    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir, **patience)

    assert raised.value.code == code
    assert sum(urlsplit(path).path == "/v1/weather" for path in server.requests) == attempts
    assert stored_files(data_dir) == {"centerline", "raceline", "laps", "stints"}
    assert set(manifest_entries(data_dir)) == stored_files(data_dir)


def test_response_above_the_size_limit_is_refused_while_it_is_read(server: FakeServer, data_dir: Path) -> None:
    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir, maximum_bytes=100)

    assert raised.value.code == "response_too_large"
    assert stored_files(data_dir) == set()


def test_bad_track_file_is_refused(server: FakeServer, data_dir: Path) -> None:
    server.serve("centerline", Reply(body=b"# x_m,y_m\n1,2\n"))

    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir)

    assert raised.value.code == "malformed_response"
    assert not (data_dir / "manifest.json").exists()


def test_malformed_field_is_named_in_the_error(server: FakeServer, data_dir: Path) -> None:
    server.serve("weather", Reply(body=b'[{"date": "2026-11-06T19:00:00+00:00", "air_temperature": 20}]'))

    with pytest.raises(DownloadError, match="0.pressure") as raised:
        run_fetch(server, data_dir)

    assert raised.value.code == "malformed_response"


def test_temporary_failure_is_retried_with_a_growing_wait(
    server: FakeServer,
    data_dir: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging(LogLevel.INFO)
    weather = SyntheticSession().files()["weather"]
    server.serve("weather", Reply(status=429), Reply(status=500), Reply(body=weather))
    clock = FakeClock()

    run_fetch(server, data_dir, clock=clock, minimum_interval_seconds=0.0)

    assert clock.waits == [2.0, 4.0]
    log = capsys.readouterr().err
    assert log.count('"event": "download_retried"') == 2
    assert set(manifest_entries(data_dir)) == set(NAMES)


def test_requests_are_at_least_two_seconds_apart(server: FakeServer, data_dir: Path) -> None:
    clock = FakeClock()

    run_fetch(server, data_dir, clock=clock)

    assert clock.waits == [2.0] * (len(NAMES) - 1)


def test_neither_the_log_nor_the_error_carries_the_car_number_or_the_address(
    server: FakeServer,
    data_dir: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    configure_logging(LogLevel.DEBUG)
    server.serve("location", Reply(status=500))

    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir)

    text = capsys.readouterr().err + str(raised.value)
    assert "driver_number" not in text
    assert server.url not in text
    assert raised.value.__suppress_context__


def test_host_outside_the_allowed_ones_is_not_requested(server: FakeServer) -> None:
    downloader = Downloader(DownloadPolicy(allowed_origins=frozenset({"https://api.openf1.org"})))

    with pytest.raises(DownloadError) as raised:
        downloader.get(f"{server.url}/v1/weather", file="weather")

    assert raised.value.code == "host_refused"
    assert server.requests == []


def test_faster_deleted_lap_and_faster_wet_lap_are_not_chosen(server: FakeServer, data_dir: Path) -> None:
    session = SyntheticSession()
    session.laps += [lap_row(6, 88, LAP_TIME - 3), lap_row(2, 55, LAP_TIME - 2)]
    session.stints += [stint_row(55, "INTERMEDIATE")]
    session.race_control += [race_control_row("CAR 88 (SYN) TIME 1:00.000 DELETED - TRACK LIMITS LAP 6 16:07:36")]
    serve_session(server, session)

    run_fetch(server, data_dir)

    assert lap_requests(server) == [
        ("car_data", str(DRIVER_NUMBER)),
        ("location", str(DRIVER_NUMBER)),
        ("car_data", str(RIVAL_NUMBER)),
        ("location", str(RIVAL_NUMBER)),
    ]


def test_lap_other_than_the_one_named_in_the_spec_is_refused(server: FakeServer, data_dir: Path) -> None:
    session = SyntheticSession()
    session.laps += [lap_row(9, DRIVER_NUMBER, LAP_TIME - 1)]
    serve_session(server, session)

    with pytest.raises(SelectionError, match="lap 9"):
        run_fetch(server, data_dir)

    assert stored_files(data_dir) == set(NAMES) - set(LAP_NAMES)


def test_upgrade_requests_only_the_files_of_the_other_cars(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    for name in ("car_data_rank_2", "location_rank_2"):
        (data_dir / manifest_entries(data_dir)[name]["path"]).unlink()
    server.requests.clear()

    run_fetch(server, data_dir)

    assert lap_requests(server) == [("car_data", str(RIVAL_NUMBER)), ("location", str(RIVAL_NUMBER))]
    assert len(server.requests) == 2


def test_only_the_best_lap_of_each_of_the_fastest_cars_is_requested(server: FakeServer, data_dir: Path) -> None:
    session = SyntheticSession()
    session.laps += [lap_row(8, RIVAL_NUMBER, LAP_TIME + 4), lap_row(2, 55, LAP_TIME + 6)]
    session.stints += [stint_row(55, "HARD")]
    serve_session(server, session)

    run_fetch_of(replace(EVENT, compared_cars=2), server, data_dir)

    assert [car for _, car in lap_requests(server)] == [str(DRIVER_NUMBER)] * 2 + [str(RIVAL_NUMBER)] * 2


def test_rows_of_another_car_are_refused_without_naming_it(server: FakeServer, data_dir: Path) -> None:
    server.serve(f"location:{RIVAL_NUMBER}", Reply(body=SyntheticSession().files()["location"]))

    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir)

    assert raised.value.code == "malformed_response"
    assert str(DRIVER_NUMBER) not in str(raised.value) and str(RIVAL_NUMBER) not in str(raised.value)
    assert stored_files(data_dir) == set(NAMES) - {"location_rank_2"}


def test_altered_file_of_another_car_is_refused_before_any_request(server: FakeServer, data_dir: Path) -> None:
    run_fetch(server, data_dir)
    altered = data_dir / manifest_entries(data_dir)["location_rank_2"]["path"]
    altered.write_bytes(b"[]")
    server.requests.clear()

    with pytest.raises(AlteredFileError) as raised:
        run_fetch(server, data_dir)

    assert raised.value.path == altered
    assert server.requests == []


@pytest.mark.parametrize(("reply", "code", "attempts"), FAILURES.values(), ids=FAILURES.keys())
def test_failed_download_of_another_car_leaves_no_file_and_no_manifest_entry(
    server: FakeServer,
    data_dir: Path,
    reply: Reply,
    code: str,
    attempts: int,
) -> None:
    server.serve(f"location:{RIVAL_NUMBER}", reply)
    patience: dict[str, Any] = {"timeout_seconds": 0.3} if code == "timeout" else {}

    with pytest.raises(DownloadError) as raised:
        run_fetch(server, data_dir, **patience)

    assert raised.value.code == code
    assert lap_requests(server).count(("location", str(RIVAL_NUMBER))) == attempts
    assert stored_files(data_dir) == set(NAMES) - {"location_rank_2"}
    assert set(manifest_entries(data_dir)) == set(NAMES) - {"location_rank_2"}
