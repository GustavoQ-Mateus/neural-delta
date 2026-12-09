from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class BoxMargins:
    upstream: float
    downstream: float
    lateral: float


REFERENCE_SPEED = 70.0
AIR_DENSITY = 1.225
KINEMATIC_VISCOSITY = 1.5e-5
TURBULENCE_INTENSITY = 0.005
EDDY_VISCOSITY_RATIO = 10.0

DOMAIN_UPSTREAM = 15.0
DOMAIN_DOWNSTREAM = 40.0
DOMAIN_HALF_WIDTH = 10.0
DOMAIN_HEIGHT = 12.0

STREAMLINE_UPSTREAM_OFFSET = 1.0
STREAMLINE_GROUND_CLEARANCE = 0.03
STREAMLINE_TOP_MARGIN = 0.2

WAKE_DOWNSTREAM_OFFSET = 0.5
WAKE_HALF_WIDTH = 1.5
WAKE_GROUND_CLEARANCE = 0.02
WAKE_HEIGHT = 1.5
WAKE_COLUMNS = 61
WAKE_ROWS = 38

UNDERBODY_MARGINS = BoxMargins(upstream=0.3, downstream=0.5, lateral=0.1)
UNDERBODY_HEIGHT = 0.15
NEAR_MARGINS = BoxMargins(upstream=1.0, downstream=2.0, lateral=0.5)
NEAR_TOP_MARGIN = 0.6
WAKE_MARGINS = BoxMargins(upstream=2.0, downstream=10.0, lateral=1.5)
WAKE_TOP_MARGIN = 1.5

LOCATION_IN_MESH_OFFSET = (1.0137, 1.0291, 1.0073)

DEFAULT_CHECKPOINT_SECONDS = 600


@dataclass(frozen=True, slots=True)
class MeshLevel:
    name: str
    base_cell: float
    surface_levels: tuple[int, int]
    feature_level: int
    underbody_level: int
    near_level: int
    wake_level: int
    surface_layers: int
    iterations: int
    streamline_columns: int
    streamline_rows: int


MESH_LEVELS = {
    level.name: level
    for level in (
        MeshLevel("coarse", 1.0, (4, 5), 5, 4, 3, 2, 1, 300, 7, 4),
        MeshLevel("standard", 0.8, (6, 7), 7, 5, 4, 3, 3, 7000, 21, 8),
        MeshLevel("fine", 0.64, (6, 7), 7, 5, 4, 3, 3, 7000, 21, 8),
    )
}
