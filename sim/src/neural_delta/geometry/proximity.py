from typing import Any

import numpy as np
from numpy.typing import NDArray
from scipy import sparse, spatial  # pyright: ignore[reportMissingTypeStubs]
from scipy.sparse import csgraph  # pyright: ignore[reportMissingTypeStubs]

UNTYPED_SPATIAL: Any = spatial
UNTYPED_SPARSE: Any = sparse
UNTYPED_CSGRAPH: Any = csgraph


def pairs_within(points: NDArray[np.float64], distance: float) -> NDArray[np.int64]:
    pairs = _tree(points).query_pairs(distance, output_type="ndarray")
    return np.asarray(pairs, dtype=np.int64).reshape(-1, 2)


def clusters_of(count: int, pairs: NDArray[np.int64]) -> NDArray[np.int64]:
    links = UNTYPED_SPARSE.coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])), shape=(count, count))
    _, labels = UNTYPED_CSGRAPH.connected_components(links, directed=False)
    return np.asarray(labels, dtype=np.int64)


def nearest_neighbour_distances(points: NDArray[np.float64]) -> NDArray[np.float64]:
    distances = _tree(points).query(points, k=2)[0]
    return np.asarray(distances[:, 1], dtype=np.float64)


def nearest_indices(
    points: NDArray[np.float64], queries: NDArray[np.float64]
) -> tuple[NDArray[np.int64], NDArray[np.float64]]:
    distances, indices = _tree(points).query(queries, k=1)
    return np.asarray(indices, dtype=np.int64), np.asarray(distances, dtype=np.float64)


def _tree(points: NDArray[np.float64]) -> Any:
    return UNTYPED_SPATIAL.cKDTree(points)
