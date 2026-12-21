import math
import unittest

import geohive
from geohive.grid import _js_round


CITY_SAMPLES = {
    "044": (13.0827, 80.2707, "CHN"),   # Chennai
    "080": (12.9716, 77.5946, "BLR"),   # Bangalore
    "040": (17.3850, 78.4867, "HYD"),   # Hyderabad
    "079": (23.0225, 72.5714, "AMD"),   # Ahmedabad
    "020": (18.5204, 73.8567, "PUN"),   # Pune
    "011": (28.6139, 77.2090, "DEL"),   # Delhi NCR
    "022": (19.0760, 72.8777, "BOM"),   # Mumbai
    "033": (22.5726, 88.3639, "CCU"),   # Kolkata
    "0836": (15.3647, 75.1240, "HBD"),  # Hubli-Dharwad
    "08232": (12.5218, 76.8951, "MDY"), # Mandya
    "02692": (22.5645, 72.9289, "ANA"), # Anand
}


class TestGeohive(unittest.TestCase):
    def test_all_11_cities_loaded(self):
        self.assertEqual(len(geohive.CITY_CONFIGS), 11)
        cities = geohive.list_cities()
        self.assertEqual(len(cities), 11)
        names = [c["name"] for c in cities]
        self.assertEqual(names, sorted(names))
        # Verify optional UI metadata merged from ship-client city_configs.py
        self.assertEqual(geohive.get_city_config("044")["state"], "Tamil Nadu")
        self.assertIn("visual_barriers", geohive.get_city_config("044"))
        self.assertIn("S_LAT", geohive.get_city_config("080")["grid_constants"])

    def test_js_round_edge_cases(self):
        cases = [
            (0.0, 0),
            (0.4, 0),
            (0.49999999999999994, 0),
            (0.5, 1),
            (1.5, 2),
            (2.5, 3),
            (3.5, 4),
            (-0.4, 0),
            (-0.5, 0),
            (-0.51, -1),
            (-1.5, -1),
            (-2.5, -2),
        ]
        for val, expected in cases:
            with self.subTest(val=val):
                self.assertEqual(_js_round(val), expected)
        with self.assertRaises(ValueError):
            _js_round(float("nan"))
        with self.assertRaises(ValueError):
            _js_round(float("inf"))

    def test_every_city_roundtrip(self):
        for code, (lat, lng, prefix) in CITY_SAMPLES.items():
            with self.subTest(city=code):
                cell = geohive.get_cell(lat, lng)
                self.assertEqual(cell["status"], "Success")
                self.assertEqual(cell["cityCode"], code)
                self.assertTrue(cell["cellId"].startswith(f"{prefix}-"))
                self.assertTrue(cell["quadrant"].startswith(prefix))
                self.assertEqual(geohive.get_cell_id(lat, lng), cell["cellId"])
                self.assertEqual(geohive.get_city_code(lat, lng), code)
                self.assertEqual(geohive.get_city_code_from_cell(cell["cellId"]), code)
                self.assertEqual(geohive.get_city_code_from_prefix(prefix), code)

                region = geohive.get_region(lat, lng)
                self.assertIsNotNone(region)
                self.assertEqual(region["cityCode"], code)
                self.assertEqual(region["regionCode"], cell["quadrant"])

                center = geohive.get_cell_center(cell["cellId"])
                self.assertIsNotNone(center)
                self.assertEqual(geohive.get_cell_id(center["lat"], center["lng"]), cell["cellId"])

                poly = geohive.get_cell_polygon(cell["cellId"])
                self.assertIsNotNone(poly)
                self.assertEqual(len(poly), 6)
                self.assertTrue(geohive.is_point_in_polygon((center["lat"], center["lng"]), poly))

    def test_city_code_hint(self):
        # Valid hint
        cell = geohive.get_cell(12.9716, 77.5946, city_code="080")
        self.assertEqual(cell["cityCode"], "080")
        self.assertEqual(cell["status"], "Success")
        # Wrong hint falls back to actual city
        cell2 = geohive.get_cell(12.9716, 77.5946, city_code="044")
        self.assertEqual(cell2["cityCode"], "080")
        self.assertEqual(cell2["status"], "Success")

    def test_out_of_bounds_and_invalid_null_safe(self):
        for bad in [(0.0, 0.0), (51.5, -0.1), (math.nan, 77.5), (12.9, math.inf)]:
            with self.subTest(bad=bad):
                res = geohive.get_cell(bad[0], bad[1])
                self.assertIsNone(res["cellId"])
                self.assertIsNone(res["cityCode"])
                self.assertIsNone(geohive.get_cell_id(bad[0], bad[1]))
                self.assertIsNone(geohive.get_city_code(bad[0], bad[1]))
                self.assertIsNone(geohive.get_region(bad[0], bad[1]))

        self.assertIsNone(geohive.get_cell_center(None))
        self.assertIsNone(geohive.get_cell_center("BAD"))
        self.assertIsNone(geohive.get_cell_center("BLR-NE-XXYY"))
        self.assertIsNone(geohive.get_cell_polygon("UNKNOWN-XX-0000"))
        self.assertIsNone(geohive.get_city_code_from_cell(None))
        self.assertIsNone(geohive.get_city_config("999"))

    def test_rings_and_neighbors(self):
        self.assertEqual(geohive.compute_ring_count(0), 0)
        self.assertEqual(geohive.compute_ring_count(-100), 0)
        self.assertEqual(geohive.compute_ring_count(500), 1)
        self.assertEqual(geohive.compute_ring_count(2000), 2)

        blr = geohive.get_cell_id(12.9716, 77.5946)
        ring1 = geohive.get_ring_cells(blr, 1)
        self.assertIn(blr, ring1)
        self.assertEqual(len(ring1), 11)  # 3 rows + 2 neighbouring columns of 4

        # Geometric neighbors (center + 6 ring-1 = 7, center + 18 ring-2 = 19)
        n0 = geohive.get_neighbor_cells(blr, rings=0)
        n1 = geohive.get_neighbor_cells(blr, rings=1)
        n2 = geohive.get_neighbor_cells(blr, rings=2)
        self.assertEqual(n0, [blr])
        self.assertEqual(len(n1), 7)
        self.assertEqual(len(n2), 19)
        self.assertEqual(n2[0], blr)
        self.assertTrue(all("-" in cid for cid in n2))

        n2_flat = geohive.get_neighbor_cells(blr, rings=2, strip_hyphens=True)
        self.assertEqual(len(n2_flat), 19)
        self.assertEqual(n2_flat[0], blr.replace("-", ""))
        self.assertTrue(all("-" not in cid for cid in n2_flat))


if __name__ == "__main__":
    unittest.main()
