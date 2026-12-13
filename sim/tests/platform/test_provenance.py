import platform
from importlib import metadata

from neural_delta.platform.provenance import TRACKED_PACKAGES, environment_versions


def test_every_tracked_package_is_installed() -> None:
    installed = {distribution.metadata["Name"].lower() for distribution in metadata.distributions()}

    assert set(TRACKED_PACKAGES) <= installed


def test_environment_versions_report_python_os_and_every_tracked_package() -> None:
    versions = environment_versions()

    assert set(versions) == {"python", "os", *TRACKED_PACKAGES}
    assert versions["python"] == platform.python_version()
    assert all(versions[name] == metadata.version(name) for name in TRACKED_PACKAGES)
