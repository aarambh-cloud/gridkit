# gridkit (Node / TypeScript)

Pure hexagonal spatial grid library for city cells, quadrants, rings, and polygons — zero runtime dependencies, exact 1:1 parity with Python `gridkit`.

Ships dual CommonJS + ESM + TypeScript declarations (compatible with TypeScript 4.5+ and Node 16+).

## Install (from GitHub Release)

```bash
npm install "https://github.com/aarambh-cloud/gridkit/releases/download/v0.2.0/gridkit-0.2.0.tgz"
```

## API Parity (Python ↔ Node)

| Python | Node / TS | Return |
|---|---|---|
| `CITY_CONFIGS` | `CITY_CONFIGS` | `Record<string, CityConfig>` |
| `METERS_PER_DEGREE_LAT` | `METERS_PER_DEGREE_LAT` | `111320` |
| `CELL_SIZE_METERS` | `CELL_SIZE_METERS` | `number` |
| `get_city_config(code)` | `getCityConfig(code)` | `CityConfig \| null` |
| `get_city_code_from_prefix(prefix)` | `getCityCodeFromPrefix(prefix)` | `string \| null` |
| `list_cities()` | `listCities()` | `{ code, name, prefix, state }[]` |
| `detect_city(lat, lng, city_code?)` | `detectCity(lat, lng, cityCode?)` | `[cityCode, CityConfig] \| null` |
| `get_city_code(lat, lng)` | `getCityCode(lat, lng)` | `string \| null` |
| `get_city_code_from_cell(cell_id)` | `getCityCodeFromCell(cellId)` | `string \| null` |
| `is_point_in_polygon(pt, poly)` | `isPointInPolygon(pt, poly)` | `boolean` |
| `get_region(lat, lng)` | `getRegion(lat, lng)` | `{ cityCode, regionCode } \| null` |
| `get_cell(lat, lng, city_code?)` | `getCell(lat, lng, cityCode?)` | `{ cellId, quadrant, cityCode, status }` |
| `get_cell_id(lat, lng, city_code?)` | `getCellId(lat, lng, cityCode?)` | `string \| null` |
| `get_cell_center(cell_id)` | `getCellCenter(cellId)` | `{ lat, lng } \| null` |
| `get_cell_polygon(cell_id)` | `getCellPolygon(cellId)` | `[number, number][] \| null` |
| `compute_ring_count(radius_meters)` | `computeRingCount(radiusMeters)` | `number` |
| `get_ring_cells(cell_id, k=1)` | `getRingCells(cellId, k = 1)` | `string[]` |
| `get_neighbor_cells(cell_id, rings=2, strip_hyphens=False)` | `getNeighborCells(cellId, rings = 2, stripHyphens = false)` | `string[]` |

## Build & Test

```bash
npm run build
npm test
```
