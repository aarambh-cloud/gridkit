# gridkit

Pure hexagonal spatial grid library for city cells, quadrants, rings, and polygons — **zero runtime dependencies** and **exact Python ↔ Node/TypeScript parity** backed by a single canonical `data/cities.json`.

## Architecture

```mermaid
flowchart LR
    C["data/cities.json\n(single source of truth)"] --> S["scripts/sync_cities.py"]
    S --> PY["python/src/gridkit/cities.json"]
    S --> NJ["node/src/cities.json"]
    S --> NT["node/src/citiesData.ts"]
    PY --> WHL["gridkit-x.y.z-py3-none-any.whl\n(Python 3.9+ stdlib)"]
    NJ --> TGZ["gridkit-x.y.z.tgz\n(Dual CJS + ESM + .d.ts)"]
    NT --> TGZ
```

- **Python (`python/`)**: Pure stdlib (`gridkit`). Exact JavaScript `Math.round()` half-up parity.
- **Node / TypeScript (`node/`)**: Zero runtime dependencies, dual CommonJS + ESM + `.d.ts` (Node 16+, TypeScript 4.5+).
- **Data (`data/cities.json`)**: Single source of truth for all 11 cities. **Edit only this file**, then run `scripts/sync_cities.py`.
- **Cross-language tests**: Both Python and Node suites verify byte-exact data sync and **0 mismatches across 11,000+ coordinates** (including half-step cell boundaries).

## Install

Current release: **`v0.3.0`**

### Python (`pip`)

```bash
pip install "gridkit @ https://github.com/aarambh-cloud/gridkit/releases/download/v0.3.0/gridkit-0.3.0-py3-none-any.whl"
```

Or from the tagged source tarball:

```bash
pip install "gridkit @ https://github.com/aarambh-cloud/gridkit/archive/refs/tags/v0.3.0.tar.gz#subdirectory=python"
```

### Node / TypeScript (`npm`)

```bash
npm install "https://github.com/aarambh-cloud/gridkit/releases/download/v0.3.0/gridkit-0.3.0.tgz"
```

Works out of the box in CommonJS (`require("gridkit")`) and ESM (`import { getCell } from "gridkit"`).

## Quick Usage

### Python

```python
import gridkit

cell = gridkit.get_cell(12.9716, 77.5946)
# {'cellId': 'BLR-SE-3311', 'quadrant': 'BLRSE', 'cityCode': '080', 'status': 'Success'}

gridkit.get_cell_id(0, 0)                      # None (null-safe, never raises)
gridkit.get_city_code(12.9716, 77.5946)        # '080'
gridkit.get_cell_center("BLR-SE-3311")         # {'lat': 12.969275, 'lng': 77.592774}
gridkit.get_neighbor_cells("BLR-SE-3311", 2)   # 19 cells (center + ring 1 + ring 2)
```

### Node / TypeScript

```ts
import { getCell, getCellId, getCityCode, getCellCenter, getNeighborCells } from "gridkit";

const cell = getCell(12.9716, 77.5946);
// { cellId: 'BLR-SE-3311', quadrant: 'BLRSE', cityCode: '080', status: 'Success' }

getCellId(0, 0);                        // null (null-safe, never throws)
getCityCode(12.9716, 77.5946);          // '080'
getCellCenter("BLR-SE-3311");           // { lat: 12.969275, lng: 77.592774 }
getNeighborCells("BLR-SE-3311", 2);     // 19 cells (center + ring 1 + ring 2)
getNeighborCells("BLR-SE-3311", 2, true); // hyphen-stripped legacy format
```

## API Parity (Python ↔ Node)

Every function and constant is mirrored 1:1 with identical return shapes, statuses, and nullability:

| Python (`snake_case`) | Node / TS (`camelCase`) | Return Value |
|---|---|---|
| `CITY_CONFIGS` | `CITY_CONFIGS` | `Record<string, CityConfig>` (all cities from `cities.json`) |
| `METERS_PER_DEGREE_LAT` | `METERS_PER_DEGREE_LAT` | `111320` |
| `CELL_SIZE_METERS` | `CELL_SIZE_METERS` | `ROW_SP * 111320` (~1077 m) |
| `get_city_config(city_code)` | `getCityConfig(cityCode)` | `CityConfig \| null` |
| `get_city_code_from_prefix(prefix)` | `getCityCodeFromPrefix(prefix)` | `string \| null` |
| `list_cities()` | `listCities()` | `{ code, name, prefix, state }[]` sorted by `name` |
| `detect_city(lat, lng, city_code=None)` | `detectCity(lat, lng, cityCode?)` | `[cityCode, CityConfig] \| null` |
| `get_city_code(lat, lng)` | `getCityCode(lat, lng)` | `string \| null` |
| `get_city_code_from_cell(cell_id)` | `getCityCodeFromCell(cellId)` | `string \| null` |
| `is_point_in_polygon(point, polygon)` | `isPointInPolygon(point, polygon)` | `boolean` |
| `get_region(lat, lng)` | `getRegion(lat, lng)` | `{ cityCode, regionCode } \| null` |
| `get_cell(lat, lng, city_code=None)` | `getCell(lat, lng, cityCode?)` | `{ cellId, quadrant, cityCode, status }` |
| `get_cell_id(lat, lng, city_code=None)` | `getCellId(lat, lng, cityCode?)` | `string \| null` |
| `get_cell_center(cell_id)` | `getCellCenter(cellId)` | `{ lat, lng } \| null` |
| `get_cell_polygon(cell_id)` | `getCellPolygon(cellId)` | `[number, number][] \| null` (6 hex vertices) |
| `compute_ring_count(radius_meters)` | `computeRingCount(radiusMeters)` | `number` |
| `get_ring_cells(cell_id, k=1)` | `getRingCells(cellId, k = 1)` | `string[]` (block of real cells, k each way, crosses quadrants) |
| `get_neighbor_cells(cell_id, rings=2, strip_hyphens=False)` | `getNeighborCells(cellId, rings = 2, stripHyphens = false)` | `string[]` (true hex neighbors, crosses quadrants) |

> **Rule:** Service-specific legacy names (e.g. `getAgentCityCode`, `getCityCodeFromGPS`, `getNeighboringCells`, `trueCityCode`) belong in a thin local shim inside the consuming service — never inside `gridkit`.

## Configured Cities (11)

| STD Code | City | Prefix | State |
|---|---|---|---|
| `011` | Delhi NCR | `DEL` | Delhi / NCR |
| `020` | Pune | `PUN` | Maharashtra |
| `022` | Mumbai Mega Region | `BOM` | Maharashtra |
| `033` | Kolkata | `CCU` | West Bengal |
| `040` | Hyderabad | `HYD` | Telangana |
| `044` | Chennai | `CHN` | Tamil Nadu |
| `079` | Ahmedabad | `AMD` | Gujarat |
| `080` | Bangalore | `BLR` | Karnataka |
| `0836` | Hubli-Dharwad | `HBD` | Karnataka |
| `02692` | Anand | `ANA` | Gujarat |
| `08232` | Mandya | `MDY` | Karnataka |

## Consumer Services

| Service | Language | Version | Integration |
|---|---|---|---|
| `ship-client` | Python | `v0.3.0` | Direct imports (`gridkit`) |
| `cancel-service-lsp` | Node (ESM, TS 6) | `v0.3.0` | Direct import (`getCityCode`) |
| `lsp-api-middleware` | Node (CJS, TS 4.5) | `v0.3.0` | Direct imports (`getCityCode`, `getCellId`) |
| `lsp-oms-service` | Node (CJS, TS 4.9) | `v0.3.0` | Thin `grid.util.ts` shim (`trueCityCode` + warn logs) |
| `lsp-agent-location-stream` | Node (CJS, TS 6) | `v0.3.0` | Thin `grid.util.ts` shim (`stripHyphens: true`) |
| `lsp-agent-dispatch-manager` | Node (CJS, TS 4.9) | `v0.3.0` | Thin `grid.util.ts` shim |
| `lsp-client-node-js` | Node (CJS, TS 4.9) | `v0.3.0` | Thin `grid.util.ts` shim (`number[][]` polygon type) |
| `utility-apis` | Python | Pending | Planned migration (3 active `grid_util.py` jobs) |

## Repository Layout

```text
gridkit/
├── data/
│   └── cities.json          # Canonical city definitions (edit only this file)
├── scripts/
│   └── sync_cities.py       # Copies data/cities.json -> python/ + node/
├── python/
│   ├── pyproject.toml
│   ├── src/gridkit/         # Python package (config.py, grid.py, cities.json)
│   └── tests/               # Unit + JS parity tests
├── node/
│   ├── package.json
│   ├── scripts/build.mjs    # Dual CJS + ESM + .d.ts build script
│   ├── src/                 # TS package (config.ts, grid.ts, types.ts, citiesData.ts)
│   └── tests/               # Unit + Python parity tests
├── CONTRIBUTING.md          # How to add a city, add a function, and cut a release
└── README.md
```

## Contributing & Releasing

See [CONTRIBUTING.md](CONTRIBUTING.md) for step-by-step instructions on adding a new city, adding a new function, running parity tests, building artifacts, and publishing a GitHub Release.
