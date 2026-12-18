# gridkit

Pure hexagonal spatial grid library for city cells, quadrants, rings, and polygons — with exact JS/Python parity.

## Layout

- `data/cities.json` — single source of truth for all 11 cities (edit only this file)
- `python/` — pure Python stdlib package (`gridkit`)
- `scripts/sync_cities.py` — copies `data/cities.json` into each language package (guarded by tests)

## Python Install (from GitHub Release)

```bash
pip install "gridkit @ https://github.com/aarambh-cloud/gridkit/releases/download/v0.1.0/gridkit-0.1.0-py3-none-any.whl"
```

Or directly from the tagged source tarball:

```bash
pip install "gridkit @ https://github.com/aarambh-cloud/gridkit/archive/refs/tags/v0.1.0.tar.gz#subdirectory=python"
```
