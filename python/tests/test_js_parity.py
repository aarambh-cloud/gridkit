import json
import pathlib
import random
import shutil
import subprocess
import unittest

import gridkit
from gridkit.grid import _js_round


JS_HARNESS = r"""
const fs = require('fs');
const data = JSON.parse(fs.readFileSync(0, 'utf8'));
const CITIES = data.cities;
const points = data.points;
const roundInputs = data.roundInputs;

function isPointInPolygon(point, polygon) {
  const y = point[0], x = point[1];
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][1], yi = polygon[i][0];
    const xj = polygon[j][1], yj = polygon[j][0];
    const intersect = (yi > y !== yj > y) && (x < ((xj - xi) * (y - yi)) / (yj - yi) + xi);
    if (intersect) inside = !inside;
  }
  return inside;
}

function getCell(lat, lng) {
  let code = null, cfg = null;
  for (const key of Object.keys(CITIES)) {
    const gc = CITIES[key].grid_constants;
    if (lat >= gc.LAT_MIN && lat <= gc.LAT_MAX && lng >= gc.LNG_MIN && lng <= gc.LNG_MAX) {
      code = key; cfg = CITIES[key]; break;
    }
  }
  if (!cfg) return { cellId: null, cityCode: null, quadrant: null };
  const gc = cfg.grid_constants;
  const ci = Math.round((lng - gc.LNG_MIN) / gc.COL_SP);
  const isOdd = ci % 2 !== 0;
  const ri = Math.round((lat - (isOdd ? gc.ODD_OF : 0) - gc.LAT_MIN) / gc.ROW_SP);
  const clng = gc.LNG_MIN + ci * gc.COL_SP;
  const clat = gc.LAT_MIN + ri * gc.ROW_SP + (isOdd ? gc.ODD_OF : 0);
  if (clat < gc.LAT_MIN || clat > gc.LAT_MAX || clng < gc.LNG_MIN || clng > gc.LNG_MAX) {
    return { cellId: null, cityCode: code, quadrant: `${cfg.prefix}-U` };
  }
  let quad = null;
  for (const q of cfg.quadrants) {
    if (isPointInPolygon([clat, clng], q.polygon)) { quad = q; break; }
  }
  if (!quad) return { cellId: null, cityCode: code, quadrant: `${cfg.prefix}U` };
  const qRow = Math.max(0, Math.round((clat - quad.origin.lat) / gc.ROW_SP));
  const qCol = Math.max(0, Math.round((clng - quad.origin.lng) / gc.COL_SP));
  const cellId = `${cfg.prefix}-${quad.code}-${String(qRow).padStart(2, '0')}${String(qCol).padStart(2, '0')}`;
  return { cellId, cityCode: code, quadrant: `${cfg.prefix}${quad.code}` };
}

const out = {
  rounds: roundInputs.map((x) => {
    const r = Math.round(x);
    return Object.is(r, -0) ? 0 : r;
  }),
  cells: points.map(([lat, lng]) => getCell(lat, lng)),
};
console.log(JSON.stringify(out));
"""


@unittest.skipUnless(shutil.which("node"), "Node.js not available")
class TestJsParity(unittest.TestCase):
    def test_parity_with_js_across_all_11_cities(self):
        rng = random.Random(42)
        points = []

        # Random points + exact midpoints/edges across all 11 cities
        for code, cfg in gridkit.CITY_CONFIGS.items():
            gc = cfg["grid_constants"]
            for _ in range(900):
                lat = rng.uniform(gc["LAT_MIN"], gc["LAT_MAX"])
                lng = rng.uniform(gc["LNG_MIN"], gc["LNG_MAX"])
                points.append([lat, lng])
            # Exact half-step boundary points (where banker's rounding fails)
            for ci in range(0, 10):
                for ri in range(0, 10):
                    lng = gc["LNG_MIN"] + (ci + 0.5) * gc["COL_SP"]
                    lat = gc["LAT_MIN"] + (ri + 0.5) * gc["ROW_SP"]
                    points.append([lat, lng])

        # Out-of-bounds points
        points.extend([[10.0, 75.0], [25.0, 80.0], [35.0, 77.0]])

        round_inputs = [
            0.0, 0.4, 0.49999999999999994, 0.5, 1.5, 2.5, 3.5, 4.5, 10.5,
            -0.0, -0.4, -0.5, -1.5, -2.5, -3.5,
        ]
        for _ in range(500):
            round_inputs.append(rng.uniform(-50, 50))

        payload = json.dumps({
            "cities": gridkit.CITY_CONFIGS,
            "points": points,
            "roundInputs": round_inputs,
        })
        proc = subprocess.run(
            ["node", "-e", JS_HARNESS],
            input=payload,
            text=True,
            capture_output=True,
            check=True,
        )
        js_out = json.loads(proc.stdout)

        for x, js_r in zip(round_inputs, js_out["rounds"]):
            self.assertEqual(_js_round(x), js_r, f"round mismatch for {x!r}")

        mismatches = 0
        for (lat, lng), js_cell in zip(points, js_out["cells"]):
            py_cell = gridkit.get_cell(lat, lng)
            if (
                py_cell["cellId"] != js_cell["cellId"]
                or py_cell["cityCode"] != js_cell["cityCode"]
                or py_cell["quadrant"] != js_cell["quadrant"]
            ):
                mismatches += 1
        self.assertEqual(mismatches, 0, f"{mismatches} cell mismatches across {len(points)} points")

    def test_parity_against_live_dispatch_ts_source(self):
        # Also sanity-check cities.json matches the repo file that owns Mandya (08232).
        cities_path = pathlib.Path(gridkit.__file__).parent / "cities.json"
        canonical_path = pathlib.Path(__file__).resolve().parents[2] / "data" / "cities.json"
        self.assertEqual(cities_path.read_text(encoding="utf-8"), canonical_path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
