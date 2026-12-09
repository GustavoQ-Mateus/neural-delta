import hashlib
import json
import os
import subprocess
import sysconfig
from pathlib import Path
from typing import Any

import numpy as np
import pytest
from numpy.typing import NDArray

from neural_delta.aero.mode import AeroMode
from neural_delta.geometry import design
from neural_delta.geometry.car import Car
from neural_delta.geometry.export import load_geometry
from neural_delta.geometry.gltf import gltf_to_fia, read_glb
from neural_delta.geometry.mesh import TriangleMesh, self_intersections
from neural_delta.geometry.proximity import nearest_neighbour_distances

ENTRY_POINT = Path(sysconfig.get_path("scripts")) / "neural-delta"
REGIONS = ["body", "wheel_front_left", "wheel_front_right", "wheel_rear_left", "wheel_rear_right"]
FILE_NAMES = ["CORNER_MODE.glb", "CORNER_MODE.stl", "STRAIGHT_MODE.glb", "STRAIGHT_MODE.stl", "geometry.json"]
SURFACE_CHECK_TOLERANCE = 1e-6


def stl_regions(path: Path) -> dict[str, NDArray[np.float64]]:
    regions: dict[str, list[str]] = {}
    current: list[str] = []
    for line in path.read_text(encoding="ascii").splitlines():
        if line.startswith("solid "):
            current = regions.setdefault(line.removeprefix("solid "), [])
        elif line.startswith("vertex "):
            current.append(line.removeprefix("vertex "))
    return {
        name: np.array([vertex.split() for vertex in vertices], dtype=np.float64).reshape(-1, 3, 3)
        for name, vertices in regions.items()
    }


def digests(directory: Path) -> dict[str, str]:
    return {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(directory.iterdir())}


def test_same_generator_version_writes_files_with_the_same_hash(exported_geometry: Path, tmp_path: Path) -> None:
    environment = {
        **os.environ,
        "ND_DATA_DIR": str(tmp_path / "data"),
        "ND_MLFLOW_TRACKING_URI": "sqlite:///unused",
    }

    result = subprocess.run(
        [str(ENTRY_POINT), "geometry", "build"],
        env=environment,
        capture_output=True,
        text=True,
        encoding="utf-8",
        check=False,
    )

    assert result.returncode == 0, result.stderr
    repeated = tmp_path / "data" / "geometry" / design.GEOMETRY_VERSION
    assert result.stdout.strip() == str(repeated)
    assert sorted(digests(repeated)) == FILE_NAMES
    assert digests(repeated) == digests(exported_geometry)


def test_geometry_file_records_the_hash_of_each_mode_file(exported_geometry: Path) -> None:
    description = load_geometry(exported_geometry)
    written = digests(exported_geometry)

    assert description.geometry_version == design.GEOMETRY_VERSION
    assert description.regulation_edition == "2026-C-Iss21"
    assert description.ground_height == pytest.approx(-0.04)
    assert 1.0 < description.reference_area < 2.0
    for mode in AeroMode:
        files = description.modes[mode]
        assert (files.stl.path, files.glb.path) == (f"{mode.value}.stl", f"{mode.value}.glb")
        assert files.stl.sha256 == written[files.stl.path]
        assert files.glb.sha256 == written[files.glb.path]


def test_geometry_file_has_only_the_agreed_fields(exported_geometry: Path) -> None:
    document: dict[str, Any] = json.loads((exported_geometry / "geometry.json").read_bytes())

    assert sorted(document) == [
        "geometry_version",
        "ground_height",
        "modes",
        "reference_area",
        "regulation_edition",
        "wheels",
    ]
    assert sorted(document["wheels"]) == REGIONS[1:]
    assert sorted(document["wheels"]["wheel_front_left"]) == ["axis", "center", "radius"]


@pytest.mark.parametrize("mode", list(AeroMode))
def test_stl_has_one_closed_solid_per_region(mode: AeroMode, exported_geometry: Path) -> None:
    regions = stl_regions(exported_geometry / f"{mode.value}.stl")

    assert list(regions) == REGIONS
    for name, triangles in regions.items():
        _, indices = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
        corners = indices.reshape(-1, 3)
        directed = corners[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)
        _, shared = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
        _, same_direction = np.unique(directed, axis=0, return_counts=True)
        assert (shared == 2).all(), name
        assert (same_direction == 1).all(), name


@pytest.mark.parametrize("mode", list(AeroMode))
def test_no_triangle_of_the_stl_crosses_another_triangle_of_its_region(mode: AeroMode, exported_geometry: Path) -> None:
    regions = stl_regions(exported_geometry / f"{mode.value}.stl")

    for name, triangles in regions.items():
        vertices, indices = np.unique(triangles.reshape(-1, 3), axis=0, return_inverse=True)
        mesh = TriangleMesh(vertices=vertices, triangles=indices.reshape(-1, 3).astype(np.int64))
        assert len(self_intersections(mesh)) == 0, name


@pytest.mark.parametrize("mode", list(AeroMode))
def test_no_two_vertices_of_the_stl_are_closer_than_the_surface_check_tolerance(
    mode: AeroMode,
    exported_geometry: Path,
) -> None:
    regions = stl_regions(exported_geometry / f"{mode.value}.stl")
    every_vertex = np.concatenate([triangles.reshape(-1, 3) for triangles in regions.values()])
    diagonal = float(np.linalg.norm(np.ptp(every_vertex, axis=0)))

    for name, triangles in regions.items():
        vertices = np.unique(triangles.reshape(-1, 3), axis=0)
        assert nearest_neighbour_distances(vertices).min() > SURFACE_CHECK_TOLERANCE * diagonal, name


@pytest.mark.parametrize("mode", list(AeroMode))
def test_stl_is_in_meters_in_the_fia_frame(mode: AeroMode, exported_geometry: Path) -> None:
    regions = stl_regions(exported_geometry / f"{mode.value}.stl")
    body = regions["body"].reshape(-1, 3)

    assert -2 < body[:, 0].min() < 0 < 3.4 < body[:, 0].max() < 5
    assert 0 < body[:, 2].min() < body[:, 2].max() < 1
    assert regions["wheel_front_right"][..., 1].min() > 0
    assert regions["wheel_rear_left"][..., 1].max() < 0
    assert regions["wheel_front_left"][..., 2].min() == pytest.approx(-0.045, abs=1e-6)


@pytest.mark.parametrize("mode", list(AeroMode))
def test_glb_holds_the_same_car_in_the_gltf_frame(mode: AeroMode, exported_geometry: Path) -> None:
    regions = stl_regions(exported_geometry / f"{mode.value}.stl")

    meshes = read_glb((exported_geometry / f"{mode.value}.glb").read_bytes())

    assert [mesh.name for mesh in meshes] == REGIONS
    for mesh in meshes:
        stl_points = regions[mesh.name].reshape(-1, 3)
        glb_points = gltf_to_fia(mesh.positions.astype(np.float64))
        assert glb_points.min(axis=0) == pytest.approx(stl_points.min(axis=0), abs=1e-5)
        assert glb_points.max(axis=0) == pytest.approx(stl_points.max(axis=0), abs=1e-5)


@pytest.mark.parametrize("mode", list(AeroMode))
def test_every_solid_is_valid_and_wheels_do_not_touch_the_body(mode: AeroMode, cars: dict[AeroMode, Car]) -> None:
    car = cars[mode]

    assert list(car.regions()) == REGIONS
    for name, solid in car.regions().items():
        assert solid.is_valid, name
    for name, wheel in car.wheels.items():
        assert car.body.distance_to(wheel) > design.SUSPENSION_CLEARANCE - 0.1, name


def test_every_wheel_touches_the_ground(exported_geometry: Path) -> None:
    description = load_geometry(exported_geometry)

    for name, wheel in description.wheels.items():
        rolling_radius = wheel.center[2] - description.ground_height
        assert rolling_radius < wheel.radius, name
        assert rolling_radius == pytest.approx(wheel.radius - 0.010), name
