# Changelog

## 0.3.1 — renamed to `geohive`

- Published on PyPI and npm as **`geohive`** (the names `gridkit` were already taken on both). Python import is now `import geohive`; Node services can keep importing `gridkit` with `"gridkit": "npm:geohive@0.3.1"`.
- Same code and same cell IDs as 0.3.0.
- `release.yml`: a `v*` tag publishes to PyPI + npm via Trusted Publishing.

## 0.3.0

Cell IDs are unchanged everywhere except Kolkata East.

- **Kolkata:** the strip south of 22.65 and east of 88.42 is now its own quadrant `E`. Before, 240 hexes shared 15 `CCU-NE-00xx` IDs; 233 of them get a new `CCU-E-xxxx` ID. Saved zones or cells with those old IDs must be drawn again. Old rows and how to repair them: `ID_CHANGES.md`.
- **`getRingCells`:** crosses quadrant lines and returns real cells only. Every real cell returned before is still returned.
- **`getNeighborCells`:** no longer drops cells on the south and west edge of a city (Kolkata, Pune, Hubli-Dharwad, Ahmedabad).
- **Coordinates:** Python and Node follow one rule: a number, or plain decimal text such as `"12.97"`. Anything else gives no cell. Python no longer reads `True` or `"1_2"` as a number.
- **Tests:** answers frozen from the pre-gridkit service code (`tests/golden.json`), a unique-ID check for every hex, and CI.

## 0.2.0

- Node/TypeScript package next to the Python one.
- `getNeighborCells` uses the true cell centre, so about a quarter of cells get a fuller neighbour list than the old service code gave.

## 0.1.0

- Python package with 11 cities.
