import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import fs from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

import * as esmGridkit from "../dist/esm/index.js";

const require = createRequire(import.meta.url);
const cjsGridkit = require("../dist/cjs/index.js");

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(__dirname, "..", "..");

const CITY_SAMPLES = {
  "044": [13.0827, 80.2707, "CHN"],
  "080": [12.9716, 77.5946, "BLR"],
  "040": [17.385, 78.4867, "HYD"],
  "079": [23.0225, 72.5714, "AMD"],
  "020": [18.5204, 73.8567, "PUN"],
  "011": [28.6139, 77.209, "DEL"],
  "022": [19.076, 72.8777, "BOM"],
  "033": [22.5726, 88.3639, "CCU"],
  "0836": [15.3647, 75.124, "HBD"],
  "08232": [12.5218, 76.8951, "MDY"],
  "02692": [22.5645, 72.9289, "ANA"],
};

test("CJS and ESM exports match identically", () => {
  const esmKeys = Object.keys(esmGridkit).sort();
  const cjsKeys = Object.keys(cjsGridkit).sort();
  assert.deepEqual(esmKeys, cjsKeys);
  assert.equal(esmGridkit.VERSION, cjsGridkit.VERSION);
  assert.equal(esmGridkit.CELL_SIZE_METERS, cjsGridkit.CELL_SIZE_METERS);
  assert.equal(esmGridkit.getCellId(12.9716, 77.5946), cjsGridkit.getCellId(12.9716, 77.5946));
});

test("canonical cities.json is synced byte-for-byte", () => {
  const canonical = fs.readFileSync(path.join(repoRoot, "data", "cities.json"), "utf8");
  const nodeCopy = fs.readFileSync(path.join(repoRoot, "node", "src", "cities.json"), "utf8");
  assert.equal(nodeCopy, canonical);
  // The build reads citiesData.ts, not cities.json: check what is really shipped.
  assert.deepEqual(esmGridkit.CITY_CONFIGS, JSON.parse(canonical));
});

// Answers frozen from the pre-gridkit service code. A failure here means live cell IDs
// would change: edit the file only for a data change that is meant to move cells.
test("golden answers from the old service code", () => {
  const golden = JSON.parse(fs.readFileSync(path.join(repoRoot, "tests", "golden.json"), "utf8"));
  for (const [lat, lng, city, cell, region] of golden.points) {
    const at = `${lat},${lng}`;
    assert.equal(esmGridkit.getCityCode(lat, lng), city, at);
    assert.equal(esmGridkit.getCellId(lat, lng), cell, at);
    assert.equal(esmGridkit.getRegion(lat, lng)?.regionCode ?? null, region, at);
  }
  for (const c of golden.cells) {
    assert.deepEqual(esmGridkit.getCellCenter(c.id), c.center, c.id);
    assert.deepEqual(esmGridkit.getNeighborCells(c.id, 1).sort(), c.n1, c.id);
    assert.deepEqual(esmGridkit.getNeighborCells(c.id, 2).sort(), c.n2, c.id);
    assert.deepEqual(esmGridkit.getRingCells(c.id, 1).sort(), c.r1, c.id);
    assert.deepEqual(esmGridkit.getRingCells(c.id, 3).sort(), c.r3, c.id);
  }
});

test("all 11 cities loaded and metadata preserved", () => {
  assert.equal(Object.keys(esmGridkit.CITY_CONFIGS).length, 11);
  const cities = esmGridkit.listCities();
  assert.equal(cities.length, 11);
  const names = cities.map((c) => c.name);
  const sortedNames = [...names].sort((a, b) => (a < b ? -1 : a > b ? 1 : 0));
  assert.deepEqual(names, sortedNames);
  assert.equal(esmGridkit.getCityConfig("044")?.state, "Tamil Nadu");
  assert.ok(Array.isArray(esmGridkit.getCityConfig("044")?.visual_barriers));
  assert.ok(typeof esmGridkit.getCityConfig("080")?.grid_constants.S_LAT === "number");
});

test("every city roundtrip works", () => {
  for (const [code, [lat, lng, prefix]] of Object.entries(CITY_SAMPLES)) {
    const cell = esmGridkit.getCell(lat, lng);
    assert.equal(cell.status, "Success");
    assert.equal(cell.cityCode, code);
    assert.ok(cell.cellId?.startsWith(`${prefix}-`));
    assert.ok(cell.quadrant?.startsWith(prefix));
    assert.equal(esmGridkit.getCellId(lat, lng), cell.cellId);
    assert.equal(esmGridkit.getCityCode(lat, lng), code);
    assert.equal(esmGridkit.getCityCodeFromCell(cell.cellId), code);
    assert.equal(esmGridkit.getCityCodeFromPrefix(prefix), code);

    const region = esmGridkit.getRegion(lat, lng);
    assert.ok(region);
    assert.equal(region.cityCode, code);
    assert.equal(region.regionCode, cell.quadrant);

    const center = esmGridkit.getCellCenter(cell.cellId);
    assert.ok(center);
    assert.equal(esmGridkit.getCellId(center.lat, center.lng), cell.cellId);

    const poly = esmGridkit.getCellPolygon(cell.cellId);
    assert.ok(poly);
    assert.equal(poly.length, 6);
    assert.equal(esmGridkit.isPointInPolygon([center.lat, center.lng], poly), true);
  }
});

test("cityCode hint valid and wrong-hint fallback", () => {
  const cell = esmGridkit.getCell(12.9716, 77.5946, "080");
  assert.equal(cell.cityCode, "080");
  assert.equal(cell.status, "Success");

  const cell2 = esmGridkit.getCell(12.9716, 77.5946, "044");
  assert.equal(cell2.cityCode, "080");
  assert.equal(cell2.status, "Success");
});

test("out-of-bounds and invalid inputs are null-safe (no TypeError)", () => {
  for (const [lat, lng] of [
    [0.0, 0.0],
    [51.5, -0.1],
    [NaN, 77.5],
    [12.9, Infinity],
    [-Infinity, 77.5],
  ]) {
    const res = esmGridkit.getCell(lat, lng);
    assert.equal(res.cellId, null);
    assert.equal(res.cityCode, null);
    assert.equal(res.quadrant, null);
    assert.equal(esmGridkit.getCellId(lat, lng), null);
    assert.equal(esmGridkit.getCityCode(lat, lng), null);
    assert.equal(esmGridkit.getRegion(lat, lng), null);
    assert.equal(esmGridkit.detectCity(lat, lng), null);
  }

  assert.equal(esmGridkit.getCellCenter(null), null);
  assert.equal(esmGridkit.getCellCenter("BAD"), null);
  assert.equal(esmGridkit.getCellCenter("BLR-NE-XXYY"), null);
  assert.equal(esmGridkit.getCellPolygon("UNKNOWN-XX-0000"), null);
  assert.equal(esmGridkit.getCityCodeFromCell(null), null);
  assert.equal(esmGridkit.getCityConfig("999"), null);
  assert.equal(esmGridkit.getCityCodeFromPrefix(null), null);
});

test("rings and neighbors match expected counts and hyphen option", () => {
  assert.equal(esmGridkit.computeRingCount(0), 0);
  assert.equal(esmGridkit.computeRingCount(-100), 0);
  assert.equal(esmGridkit.computeRingCount(500), 1);
  assert.equal(esmGridkit.computeRingCount(2000), 2);

  const blr = esmGridkit.getCellId(12.9716, 77.5946);
  assert.ok(blr);
  const ring1 = esmGridkit.getRingCells(blr, 1);
  assert.ok(ring1.includes(blr));
  assert.equal(ring1.length, 11); // 3 rows + 2 neighbouring columns of 4

  const n0 = esmGridkit.getNeighborCells(blr, 0);
  const n1 = esmGridkit.getNeighborCells(blr, 1);
  const n2 = esmGridkit.getNeighborCells(blr, 2);
  assert.deepEqual(n0, [blr]);
  assert.equal(n1.length, 7);
  assert.equal(n2.length, 19);
  assert.equal(n2[0], blr);
  assert.ok(n2.every((cid) => cid.includes("-")));

  const n2Flat = esmGridkit.getNeighborCells(blr, 2, true);
  assert.equal(n2Flat.length, 19);
  assert.equal(n2Flat[0], blr.replace(/-/g, ""));
  assert.ok(n2Flat.every((cid) => !cid.includes("-")));
});

// Same rule in Python and Node: numbers or plain decimal text, nothing else.
test("coordinate input: text accepted, junk rejected", () => {
  const cases = JSON.parse(fs.readFileSync(path.join(repoRoot, "tests", "coords.json"), "utf8"));
  for (const [lat, lng] of cases.accept) {
    const at = JSON.stringify([lat, lng]);
    assert.deepEqual(esmGridkit.getCell(lat, lng), esmGridkit.getCell(12.9716, 77.5946), at);
    assert.equal(esmGridkit.getCityCode(lat, lng), "080", at);
    assert.deepEqual(esmGridkit.getRegion(lat, lng), esmGridkit.getRegion(12.9716, 77.5946), at);
  }
  for (const [lat, lng] of [...cases.reject, [undefined, 77.5946]]) {
    const at = JSON.stringify([lat, lng]);
    assert.equal(esmGridkit.getCell(lat, lng).status, "Invalid Coordinates", at);
    assert.equal(esmGridkit.getCityCode(lat, lng), null, at);
    assert.equal(esmGridkit.getRegion(lat, lng), null, at);
  }
  for (const cell of cases.badCellIds) {
    assert.equal(esmGridkit.getCellCenter(cell), null, cell);
    assert.equal(esmGridkit.getCellPolygon(cell), null, cell);
    assert.deepEqual(esmGridkit.getRingCells(cell, 1), [cell], cell);
    assert.deepEqual(esmGridkit.getNeighborCells(cell, 1), cell ? [cell] : [], cell);
  }
});

test("exact parity with Python gridkit across all 11 cities (11k+ points)", () => {
  const pySrc = path.join(repoRoot, "python", "src");
  const pyScript = [
    "import json, random, sys",
    `sys.path.insert(0, ${JSON.stringify(pySrc)})`,
    "import gridkit",
    "rng = random.Random(42)",
    "points = []",
    "for code, cfg in gridkit.CITY_CONFIGS.items():",
    "    gc = cfg['grid_constants']",
    "    for _ in range(900):",
    "        points.append([rng.uniform(gc['LAT_MIN'], gc['LAT_MAX']), rng.uniform(gc['LNG_MIN'], gc['LNG_MAX'])])",
    "    for ci in range(10):",
    "        for ri in range(10):",
    "            points.append([gc['LAT_MIN'] + (ri + 0.5) * gc['ROW_SP'], gc['LNG_MIN'] + (ci + 0.5) * gc['COL_SP']])",
    "points.extend([[10.0, 75.0], [25.0, 80.0], [35.0, 77.0]])",
    "sample_cells = [gridkit.get_cell_id(lat, lng) for lat, lng in [(13.0827,80.2707),(12.9716,77.5946),(17.385,78.4867),(28.6139,77.209),(19.076,72.8777),(22.5645,72.9289)]]",
    "out = {",
    "    'cell_size_meters': gridkit.CELL_SIZE_METERS,",
    "    'list_cities': gridkit.list_cities(),",
    "    'cells': [[lat, lng, gridkit.get_cell(lat, lng), gridkit.get_region(lat, lng)] for lat, lng in points],",
    "    'details': [{",
    "        'id': cid,",
    "        'center': gridkit.get_cell_center(cid),",
    "        'polygon': gridkit.get_cell_polygon(cid),",
    "        'ring1': gridkit.get_ring_cells(cid, 1),",
    "        'n1': gridkit.get_neighbor_cells(cid, rings=1),",
    "        'n2': gridkit.get_neighbor_cells(cid, rings=2),",
    "        'n2_flat': gridkit.get_neighbor_cells(cid, rings=2, strip_hyphens=True),",
    "    } for cid in sample_cells]",
    "}",
    "print(json.dumps(out))",
  ].join("\n");

  const pyBin = process.env.PYTHON_BIN || "python";
  const raw = execFileSync(pyBin, ["-c", pyScript], { encoding: "utf8", maxBuffer: 25 * 1024 * 1024 });
  const pyOut = JSON.parse(raw);

  assert.equal(esmGridkit.CELL_SIZE_METERS, pyOut.cell_size_meters);
  assert.deepEqual(esmGridkit.listCities(), pyOut.list_cities);

  let mismatches = 0;
  for (const [lat, lng, pyCell, pyRegion] of pyOut.cells) {
    const jsCell = esmGridkit.getCell(lat, lng);
    const jsRegion = esmGridkit.getRegion(lat, lng);
    if (
      jsCell.cellId !== pyCell.cellId ||
      jsCell.quadrant !== pyCell.quadrant ||
      jsCell.cityCode !== pyCell.cityCode ||
      jsCell.status !== pyCell.status ||
      JSON.stringify(jsRegion) !== JSON.stringify(pyRegion)
    ) {
      mismatches++;
    }
  }
  assert.equal(mismatches, 0, `${mismatches} mismatches across ${pyOut.cells.length} points`);

  for (const d of pyOut.details) {
    assert.deepEqual(esmGridkit.getCellCenter(d.id), d.center);
    assert.deepEqual(esmGridkit.getCellPolygon(d.id), d.polygon);
    assert.deepEqual(esmGridkit.getRingCells(d.id, 1), d.ring1);
    assert.deepEqual(esmGridkit.getNeighborCells(d.id, 1), d.n1);
    assert.deepEqual(esmGridkit.getNeighborCells(d.id, 2), d.n2);
    assert.deepEqual(esmGridkit.getNeighborCells(d.id, 2, true), d.n2_flat);
  }
});
