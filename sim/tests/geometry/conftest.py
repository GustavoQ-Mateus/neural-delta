from pathlib import Path

import pytest

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry.car import Car, build_car
from neural_delta.geometry.export import build_geometry


@pytest.fixture(scope="session")
def cars() -> dict[AeroMode, Car]:
    return {mode: build_car(mode) for mode in AeroMode}


@pytest.fixture(scope="session")
def exported_geometry(tmp_path_factory: pytest.TempPathFactory) -> Path:
    return build_geometry(tmp_path_factory.mktemp("data"))
