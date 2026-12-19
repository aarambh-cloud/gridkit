# gridkit (Python)

> Placeholder package name — rename before publishing.

Pure Python (stdlib only, zero runtime dependencies) hexagonal spatial grid library covering all **11 cities** (`044` Chennai, `080` Bangalore, `040` Hyderabad, `079` Ahmedabad, `020` Pune, `011` Delhi NCR, `022` Mumbai Mega Region, `033` Kolkata, `0836` Hubli-Dharwad, `08232` Mandya, `02692` Anand).

Single source of truth: `../data/cities.json` (synced into `src/gridkit/cities.json` via `python ../scripts/sync_cities.py`).

## JS / Python Parity

- Rounding uses `_js_round(x)` (`floor(x) + 1 if x - floor(x) >= 0.5 else floor(x)`), matching JavaScript `Math.round(x)` for all finite floats including `0.49999999999999994` and negative `.5` values.
- `get_neighbor_cells` and `get_ring_cells` step on whole lattice positions, so quadrant lines, odd columns and city edges never lose a cell.
- `get_cell` is always null-safe on out-of-bounds or invalid coordinates.

## Public API

| Function | Returns |
|---|---|
| `get_city_config(city_code)` | City config dict or `None` |
| `get_city_code_from_prefix(prefix)` | STD city code or `None` |
| `list_cities()` | `[{code, name, prefix, state}, ...]` |
| `detect_city(lat, lng, city_code=None)` | `(city_code, config)` or `None` |
| `get_city_code(lat, lng)` | STD city code or `None` |
| `get_city_code_from_cell(cell_id)` | STD city code or `None` |
| `is_point_in_polygon(point, polygon)` | `bool` |
| `get_region(lat, lng)` | `{cityCode, regionCode}` or `None` |
| `get_cell(lat, lng, city_code=None)` | `{cellId, quadrant, cityCode, status}` |
| `get_cell_id(lat, lng, city_code=None)` | `str \| None` |
| `get_cell_center(cell_id)` | `{lat, lng}` or `None` |
| `get_cell_polygon(cell_id)` | 6 `[[lat, lng], ...]` vertices or `None` |
| `compute_ring_count(radius_meters)` | `int` |
| `get_ring_cells(cell_id, k=1)` | `list[str]` (block of real cells, `k` each way, crosses quadrants) |
| `get_neighbor_cells(cell_id, rings=2, strip_hyphens=False)` | `list[str]` (cross-quadrant geometric hex neighbors) |

## Run Tests

```cmd
cd /d C:\AARAMBH\gridkit\python
set PYTHONPATH=src
python -m unittest discover -s tests -v
```
