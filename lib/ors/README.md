# ORS Client

A Python client for computing distance and duration matrices via a local OpenRouteService (ORS) instance. It supports health-checking the service, fetching cost matrices for subsets of points, and assembling large matrices by chunking input coordinates.

---

## Features

- **Health Check**: `check_health()` verifies ORS readiness via the `/v2/health` endpoint.
- **Matrix Retrieval**: `get_cost_matrix()` calls `/v2/matrix/driving-car` with optional `sources` and `destinations` to return cost submatrices (distance & duration).
- **Chunked Assembly**: `get_large_cost_matrix()` splits large coordinate sets into manageable chunks, queries each block, and stitches results into full `n×n` matrices.
- **Timing & Resilience**: Tracks per-call durations, prints progress, and handles errors by returning empty matrices and preserving elapsed time.

---

## Requirements

- Python 3.7+  
- `requests` library (`pip install requests`)  
- `openrouteservice` library (optional, for richer ORS interactions: `pip install openrouteservice`)  
- `numpy` (`pip install numpy`)

---

## Configuration

By default, the client points to a local ORS at http://localhost:8070/ors. Override by setting the ORS_URL constant in the code.

## Usage
```python
from ors_matrix_client import (
    check_health,
    get_cost_matrix,
    get_large_cost_matrix,
)

# 1. Verify ORS is ready
if not check_health():
    raise RuntimeError("ORS instance is not ready")

# 2. Prepare coordinates (lon, lat)
coords = [
    [8.681495, 49.41461],
    [8.687872, 49.420318],
    # ... more points
]

# 3. Fetch full matrix in one call (if small)
durations, distances, elapsed = get_cost_matrix(coords)
print("Time taken:", elapsed)

# 4. For large sets, use chunking:
dur_full, dist_full, total_time = get_large_cost_matrix(coords, chunk_size=4000)
print("Total elapsed for all chunks:", total_time)

```

## Function Reference

### check_health()
Checks the ORS health endpoint. Returns True if status is ready, else False.

### get_cost_matrix(coords, origin_idx=None, target_idx=None)
- coords: List of [lon, lat] pairs for all points.

- origin_idx: Optional list of indices into coords to use as sources.

- target_idx: Optional list of indices into coords to use as destinations.

Returns (duration_matrix, distance_matrix, elapsed_seconds). Each matrix is a NumPy 2D array.

### get_large_cost_matrix(coords, chunk_size=4000)
Breaks coords into source/target chunks of size chunk_size, calls get_cost_matrix on each block using local indices, and assembles full n×n matrices of durations and distances. Returns (duration_matrix, distance_matrix, total_elapsed).


