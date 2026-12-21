# Contributing to geohive

`geohive` enforces **one source of truth for data** (`data/cities.json`) and **1:1 parity between Python and Node/TypeScript**. Follow the exact checklists below so both packages never drift.

---

## 1. Adding or Updating a City

No math or library code needs to change.

1. **Edit only `data/cities.json`** — add a new entry keyed by its ONDC STD code (without the `std:` prefix):

   ```json
   "0821": {
     "city_name": "Mysuru",
     "prefix": "MYQ",
     "state": "Karnataka",
     "grid_constants": {
       "COL_SP": 0.008611,
       "ROW_SP": 0.009675,
       "ODD_OF": 0.004837,
       "LAT_MIN": 12.18,
       "LAT_MAX": 12.42,
       "LNG_MIN": 76.55,
       "LNG_MAX": 76.78,
       "S_LAT": 0.005586,
       "S_LNG": 0.005741
     },
     "quadrants": [
       {
         "code": "NW",
         "name": "North-West",
         "origin": { "lat": 12.3, "lng": 76.55 },
         "polygon": [
           [12.42, 76.55],
           [12.42, 76.66],
           [12.3, 76.66],
           [12.3, 76.55],
           [12.42, 76.55]
         ]
       }
     ],
     "visual_barriers": []
   }
   ```

   - `COL_SP`, `ROW_SP`, `ODD_OF` must match existing cities (same global hex cell size).
   - `prefix` must be unique across all cities (3 uppercase letters).
   - Every quadrant `polygon` must be a closed ring (first point == last point) in `[lat, lng]` order.
   - A quadrant's `origin` must sit at or below its polygon's lowest `lat` and lowest `lng`; otherwise several hexes get the same ID (the tests catch this).
   - `visual_barriers`, `name`, `state`, `S_LAT`, `S_LNG` are optional metadata.
   - **Never** edit `python/src/geohive/cities.json`, `node/src/cities.json`, or `node/src/citiesData.ts` directly.

   - **Never change the IDs of an existing city** (prefix, quadrant code, `origin`, polygon, grid constants) without an entry in `ID_CHANGES.md`: what changed, the day it went live, and how to repair old rows.

2. **Sync data into both packages:**

   ```cmd
   python scripts\sync_cities.py
   ```

   This copies `data/cities.json` to `python/src/geohive/cities.json` and `node/src/cities.json`, and regenerates `node/src/citiesData.ts`.

3. **Update test counts/samples** in:
   - `python/tests/test_grid.py` (`CITY_SAMPLES` + city count assertion)
   - `node/tests/grid.test.mjs` (`CITY_SAMPLES` + city count assertion)

4. **Run the build + parity tests** (see Section 3).
5. **Release a new minor version** (e.g. `v0.3.0`) and update consumer repos that need the new city.

---

## 2. Adding or Changing a Function

Every public function must exist in **both** Python and Node with identical behavior, return shape, and null-safety.

1. Implement in **Python** (`python/src/geohive/grid.py` or `config.py`) using `snake_case`, and export it in `python/src/geohive/__init__.py` (`__all__`).
2. Implement in **Node/TS** (`node/src/grid.ts` or `config.ts`) using `camelCase`, add types to `node/src/types.ts`, and export it in `node/src/index.ts`.
3. Follow the parity invariants:
   - Use `_js_round()` in Python (half toward `+∞`, matching JS `Math.round()`), never Python's built-in `round()`.
   - Normalize `-0` to `0` in JavaScript (`r === 0 ? 0 : r`).
   - Return `None` / `null` on invalid or out-of-bounds inputs — never throw `TypeError` on missing cities/cells.
   - Keep zero runtime dependencies in both packages.
   - Keep service-specific legacy wrappers (e.g. `trueCityCode`, `getAgentCityCode`, `getNeighboringCells`) inside each consuming service's shim, not in `geohive`.
4. Add unit tests **and** a cross-language parity assertion in `node/tests/grid.test.mjs` comparing Node output directly against Python output.
5. Update the API parity table in `README.md`.

---

## 3. Running Build & Tests

### Python tests

```cmd
set PYTHONPATH=python\src
python -m unittest discover -s python\tests -p "test_*.py"
```

### Node build & tests (includes Python ↔ Node parity test)

```cmd
cd node
set TSC_BIN=C:\AARAMBH\LSP\services\lsp-agent-dispatch-manager\node_modules\.bin\tsc.cmd
node scripts\build.mjs
node --test tests\grid.test.mjs
```

> **Note:** Build `node/` with **TypeScript 4.9.x** (or 5.x). TypeScript 6.0 deprecates `moduleResolution: "node10"` inside `node/`'s own `tsconfig`, though consumers on TS 4.5 through TS 6.0 all compile cleanly against the emitted `.d.ts` files.

---

## 4. Release Checklist

Keep Python and Node at the **same version** on every release tag.

1. **Bump version in all 4 places** (replace `X.Y.Z`):
   - `python/pyproject.toml` → `version = "X.Y.Z"`
   - `python/src/geohive/__init__.py` → `__version__ = "X.Y.Z"`
   - `node/package.json` → `"version": "X.Y.Z"`
   - `node/src/index.ts` → `export const VERSION = "X.Y.Z";`
   - Update install URLs in `README.md` and `node/README.md`.

2. **Run both test suites** (Section 3) and confirm `0` failures and `0` mismatches.

3. **Commit, tag and push** — the tag publishes both packages:

   ```cmd
   git add -A
   git commit -m "geohive vX.Y.Z: <short summary>"
   git tag vX.Y.Z
   git push origin main --tags
   ```

   `.github/workflows/release.yml` runs on every `v*` tag: tests, checks the tag equals both package versions, then publishes `geohive` to **PyPI** and **npm** with Trusted Publishing (GitHub OIDC, no tokens stored anywhere). A PyPI/npm version can never be re-uploaded, so a bad release means a new version.

4. **Verify** `https://pypi.org/project/geohive/X.Y.Z/` and `https://www.npmjs.com/package/geohive/v/X.Y.Z` are live.

---

## 5. Upgrading Consumer Services

Consumers only need a URL bump — never copy grid logic back into services.

### Python services (`requirements.txt`)

```text
geohive==X.Y.Z
```

### Node services (`package.json`)

Bump the version, then run `npm install` (updates `package-lock.json`) and `npm run build`. Services that still import `gridkit` keep the alias:

```json
"gridkit": "npm:geohive@X.Y.Z"
```

Always roll out one service at a time and check logs after each deploy.

---

## 6. Notes on Docs-Only Changes

Edits to `README.md` or `CONTRIBUTING.md` do **not** require a version bump, new release tag, or any consumer service redeploy. Just commit and push to `main`.
