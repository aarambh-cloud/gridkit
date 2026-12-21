"""Answers frozen from the pre-gridkit service code (tests/golden.json).

A failure here means live cell IDs would change. Never regenerate the file to
make it pass: edit it only for a data change that is meant to move cells.
"""

import json
import pathlib
import unittest

import geohive
from geohive.grid import _cell_at

GOLDEN = json.loads(
    (pathlib.Path(__file__).resolve().parents[2] / "tests" / "golden.json").read_text(encoding="utf-8")
)


class TestGolden(unittest.TestCase):
    def test_points(self):
        self.assertEqual({p[2] for p in GOLDEN["points"] if p[2]}, set(geohive.CITY_CONFIGS))
        for lat, lng, city, cell, region in GOLDEN["points"]:
            with self.subTest(lat=lat, lng=lng):
                self.assertEqual(geohive.get_city_code(lat, lng), city)
                self.assertEqual(geohive.get_cell_id(lat, lng), cell)
                self.assertEqual((geohive.get_region(lat, lng) or {}).get("regionCode"), region)

    def test_centers_and_neighbors(self):
        for c in GOLDEN["cells"]:
            with self.subTest(cell=c["id"]):
                self.assertEqual(geohive.get_cell_center(c["id"]), c["center"])
                self.assertEqual(sorted(geohive.get_neighbor_cells(c["id"], 1)), c["n1"])
                self.assertEqual(sorted(geohive.get_neighbor_cells(c["id"], 2)), c["n2"])
                self.assertEqual(sorted(geohive.get_ring_cells(c["id"], 1)), c["r1"])
                self.assertEqual(sorted(geohive.get_ring_cells(c["id"], 3)), c["r3"])


class TestCoordinateInput(unittest.TestCase):
    """Same rule in Python and Node: numbers or plain decimal text, nothing else (tests/coords.json)."""

    CASES = json.loads(
        (pathlib.Path(__file__).resolve().parents[2] / "tests" / "coords.json").read_text(encoding="utf-8")
    )

    def test_accepted(self):
        want = geohive.get_cell(12.9716, 77.5946)
        for lat, lng in self.CASES["accept"]:
            with self.subTest(lat=lat, lng=lng):
                self.assertEqual(geohive.get_cell(lat, lng), want)
                self.assertEqual(geohive.get_city_code(lat, lng), "080")
                self.assertEqual(geohive.get_region(lat, lng), geohive.get_region(12.9716, 77.5946))

    def test_rejected(self):
        for lat, lng in self.CASES["reject"]:
            with self.subTest(lat=lat, lng=lng):
                self.assertEqual(geohive.get_cell(lat, lng)["status"], "Invalid Coordinates")
                self.assertIsNone(geohive.get_city_code(lat, lng))
                self.assertIsNone(geohive.get_region(lat, lng))

    def test_malformed_cell_ids(self):
        for cell in self.CASES["badCellIds"]:
            with self.subTest(cell=cell):
                self.assertIsNone(geohive.get_cell_center(cell))
                self.assertIsNone(geohive.get_cell_polygon(cell))
                self.assertEqual(geohive.get_ring_cells(cell, 1), [cell])
                self.assertEqual(geohive.get_neighbor_cells(cell, 1), [cell] if cell else [])


class TestCityData(unittest.TestCase):
    """Rules every city in data/cities.json must keep."""

    def test_every_hex_has_its_own_id(self):
        for code, cfg in geohive.CITY_CONFIGS.items():
            gc = cfg["grid_constants"]
            seen = {}
            for ci in range(int((gc["LNG_MAX"] - gc["LNG_MIN"]) / gc["COL_SP"]) + 2):
                for ri in range(int((gc["LAT_MAX"] - gc["LAT_MIN"]) / gc["ROW_SP"]) + 2):
                    cell = _cell_at(code, cfg, ci, ri)["cellId"]
                    if cell:
                        self.assertNotIn(cell, seen, f"{cfg['city_name']}: {cell} at {(ci, ri)} and {seen.get(cell)}")
                        self.assertRegex(cell, r"^[A-Z]{3}-[A-Z]+-\d{4}$")
                        seen[cell] = (ci, ri)
            self.assertTrue(seen)

    def test_shared_shape(self):
        cfgs = list(geohive.CITY_CONFIGS.values())
        self.assertEqual(len({c["prefix"] for c in cfgs}), len(cfgs))
        self.assertEqual(
            len({tuple(c["grid_constants"][k] for k in ("COL_SP", "ROW_SP", "ODD_OF")) for c in cfgs}), 1
        )
        for c in cfgs:
            codes = [q["code"] for q in c["quadrants"]]
            self.assertEqual(len(set(codes)), len(codes), c["city_name"])
            for q in c["quadrants"]:
                self.assertEqual(q["polygon"][0], q["polygon"][-1], f"{c['city_name']} {q['code']} ring not closed")


if __name__ == "__main__":
    unittest.main()
