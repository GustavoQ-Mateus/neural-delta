from dataclasses import dataclass
from datetime import timedelta, timezone

RACETRACK_COMMIT = "e59595d1f3573b30d1ded6a08984935b957688e0"
RACETRACK_URL = f"https://raw.githubusercontent.com/TUMFTM/racetrack-database/{RACETRACK_COMMIT}"
OPENF1_URL = "https://api.openf1.org/v1"


@dataclass(frozen=True, slots=True)
class DataSource:
    name: str
    license: str


RACETRACK_SOURCE = DataSource(name="racetrack-database", license="LGPL-3.0")
OPENF1_SOURCE = DataSource(name="OpenF1", license="CC-BY-NC-SA-4.0")


@dataclass(frozen=True, slots=True)
class Event:
    season: int
    name: str
    session: str
    session_key: int
    local_time: timezone
    track_file: str
    expected_lap_number: int
    expected_lap_time: float
    compared_cars: int = 8

    @property
    def directory(self) -> str:
        return f"raw/openf1/{self.name}-{self.season}/{self.session}"


@dataclass(frozen=True, slots=True)
class Endpoints:
    racetrack: str = RACETRACK_URL
    openf1: str = OPENF1_URL


DEFAULT_ENDPOINTS = Endpoints()
INTERLAGOS_2026 = Event(
    season=2026,
    name="interlagos",
    session="practice_2",
    session_key=11406,
    local_time=timezone(timedelta(hours=-3)),
    track_file="SaoPaulo.csv",
    expected_lap_number=13,
    expected_lap_time=70.763,
)


@dataclass(frozen=True, slots=True)
class TrackFiles:
    centerline: str
    raceline: str


@dataclass(frozen=True, slots=True)
class SessionFiles:
    laps: str
    stints: str
    weather: str
    race_control: str
    car_data: str
    location: str


@dataclass(frozen=True, slots=True)
class LapFiles:
    car_data: str
    location: str


def comparison_files(event: Event) -> tuple[LapFiles, ...]:
    return tuple(
        LapFiles(
            car_data=f"{event.directory}/car_data_rank_{rank}.json",
            location=f"{event.directory}/location_rank_{rank}.json",
        )
        for rank in range(2, event.compared_cars + 1)
    )


def track_files(event: Event) -> TrackFiles:
    return TrackFiles(
        centerline=f"raw/racetrack-database/{event.name}/centerline.csv",
        raceline=f"raw/racetrack-database/{event.name}/raceline.csv",
    )


def session_files(event: Event) -> SessionFiles:
    return SessionFiles(
        laps=f"{event.directory}/laps.json",
        stints=f"{event.directory}/stints.json",
        weather=f"{event.directory}/weather.json",
        race_control=f"{event.directory}/race_control.json",
        car_data=f"{event.directory}/car_data.json",
        location=f"{event.directory}/location.json",
    )
