import pytest
from telemetry_cases import EVENT, SyntheticSession, store_session

from neural_delta.telemetry.reference_lap import ReferenceLap, load_reference_lap


@pytest.fixture(scope="session")
def reference(tmp_path_factory: pytest.TempPathFactory) -> ReferenceLap:
    directory = tmp_path_factory.mktemp("reference")
    store_session(directory, SyntheticSession())
    return load_reference_lap(directory, EVENT)
