"""Pure hexagonal grid math with exact JavaScript Math.round() parity."""

from __future__ import annotations

import math
import re
from typing import Any, Sequence

from .config import CITY_CONFIGS, get_city_code_from_prefix

METERS_PER_DEGREE_LAT: float = 111320.0

# ROW_SP is identical across every city in CITY_CONFIGS.
_SAMPLE_ROW_SP: float = next(iter(CITY_CONFIGS.values()))["grid_constants"]["ROW_SP"]
CELL_SIZE_METERS: float = _SAMPLE_ROW_SP * METERS_PER_DEGREE_LAT


def _js_round(x: float) -> int:
    """Match JavaScript Math.round() for all finite IEEE-754 floats.

    Python's built-in round() uses banker's rounding (half to even), whereas
    JS Math.round() always rounds .5 towards +infinity.
    """
    if not math.isfinite(x):
        raise ValueError(f"Expected finite number, got {x!r}")
    f = math.floor(x)
    return f + 1 if (x - f) >= 0.5 else f


def _round_decimals(x: float, decimals: int = 6) -> float:
    """Round float to fixed decimal places with JS half-up parity."""
    scale = 10**decimals
    return _js_round(x * scale) / scale


_DECIMAL_TEXT = re.compile(r"[ \t\r\n]*[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?[ \t\r\n]*")


def _to_coord(x: Any) -> float | None:
    """A finite number, or plain decimal text such as "12.97", as a float; anything else is None."""
    if isinstance(x, (bool, bytes, bytearray)) or (isinstance(x, str) and not _DECIMAL_TEXT.fullmatch(x)):
        return None
    try:
        n = float(x)
    except (TypeError, ValueError, OverflowError):
        return None
    return n if math.isfinite(n) else None


def _in_bbox(lat: float, lng: float, gc: dict[str, Any]) -> bool:
    return (
        gc["LAT_MIN"] <= lat <= gc["LAT_MAX"]
        and gc["LNG_MIN"] <= lng <= gc["LNG_MAX"]
    )


_ROW_COL = re.compile(r"[0-9]{4}")


def _parse_cell_id(cell_id: str | None) -> tuple[str, str, int, int] | None:
    if not cell_id or not isinstance(cell_id, str):
        return None
    parts = cell_id.split("-")
    if len(parts) < 3:
        return None
    prefix, quad_code, row_col = parts[0], parts[1], parts[2]
    if not _ROW_COL.match(row_col):
        return None
    return prefix, quad_code, int(row_col[0:2]), int(row_col[2:4])


def detect_city(
    lat: float | str,
    lng: float | str,
    city_code: str | None = None,
) -> tuple[str, dict[str, Any]] | None:
    """Find (city_code, config) whose bounding box contains (lat, lng).

    If city_code is supplied, checks that city first as a fast path, then
    falls back to scanning all configured cities.
    """
    lat_f, lng_f = _to_coord(lat), _to_coord(lng)
    if lat_f is None or lng_f is None:
        return None

    if city_code is not None:
        key = str(city_code)
        cfg = CITY_CONFIGS.get(key)
        if cfg and _in_bbox(lat_f, lng_f, cfg["grid_constants"]):
            return key, cfg

    for key, cfg in CITY_CONFIGS.items():
        if _in_bbox(lat_f, lng_f, cfg["grid_constants"]):
            return key, cfg

    return None


def get_city_code(lat: float | str, lng: float | str) -> str | None:
    """Return the STD city code (e.g. '080') containing (lat, lng), or None."""
    found = detect_city(lat, lng)
    return found[0] if found else None


def get_city_code_from_cell(cell_id: str | None) -> str | None:
    """Return the STD city code encoded in a cell ID prefix (e.g. 'BLR-NE-0412' -> '080')."""
    if not cell_id or not isinstance(cell_id, str):
        return None
    prefix = cell_id.split("-", 1)[0]
    return get_city_code_from_prefix(prefix)


def is_point_in_polygon(
    point: Sequence[float],
    polygon: Sequence[Sequence[float]],
) -> bool:
    """Ray-casting check for whether point [lat, lng] lies inside polygon."""
    if len(point) < 2:
        return False
    y, x = point[0], point[1]
    inside = False
    j = len(polygon) - 1
    for i in range(len(polygon)):
        pi = polygon[i]
        pj = polygon[j]
        if len(pi) >= 2 and len(pj) >= 2:
            yi, xi = pi[0], pi[1]
            yj, xj = pj[0], pj[1]
            intersect = ((yi > y) != (yj > y)) and (
                x < ((xj - xi) * (y - yi)) / (yj - yi) + xi
            )
            if intersect:
                inside = not inside
        j = i
    return inside


def _lattice_point(gc: dict[str, Any], ci: int, ri: int) -> tuple[float, float]:
    """Centre of the hex at lattice column ci, row ri."""
    return (
        gc["LAT_MIN"] + ri * gc["ROW_SP"] + (gc["ODD_OF"] if ci % 2 else 0.0),
        gc["LNG_MIN"] + ci * gc["COL_SP"],
    )


def _cell_at(code: str, cfg: dict[str, Any], ci: int, ri: int) -> dict[str, str | None]:
    """Cell record of the hex at lattice column ci, row ri of a city."""
    gc = cfg["grid_constants"]
    clat, clng = _lattice_point(gc, ci, ri)

    if not _in_bbox(clat, clng, gc):
        return {
            "cellId": None,
            "quadrant": f"{cfg['prefix']}-U",
            "cityCode": code,
            "status": f"Out of Bounds ({cfg['city_name']} Limits)",
        }

    matched_quad = None
    for quad in cfg["quadrants"]:
        if is_point_in_polygon((clat, clng), quad["polygon"]):
            matched_quad = quad
            break

    if matched_quad is None:
        return {
            "cellId": None,
            "quadrant": f"{cfg['prefix']}U",
            "cityCode": code,
            "status": "Invalid Quadrant (Ocean/Outskirts)",
        }

    origin = matched_quad["origin"]
    q_row = max(0, _js_round((clat - origin["lat"]) / gc["ROW_SP"]))
    q_col = max(0, _js_round((clng - origin["lng"]) / gc["COL_SP"]))

    cell_id = f"{cfg['prefix']}-{matched_quad['code']}-{q_row:02d}{q_col:02d}"
    return {
        "cellId": cell_id,
        "quadrant": f"{cfg['prefix']}{matched_quad['code']}",
        "cityCode": code,
        "status": "Success",
    }


def get_cell(
    lat: float | str,
    lng: float | str,
    city_code: str | None = None,
) -> dict[str, str | None]:
    """Resolve (lat, lng) to a hex cell record.

    Always null-safe; never raises. Coordinates may be numbers or plain decimal text ("12.97").
    Returns: {"cellId": str | None, "quadrant": str | None, "cityCode": str | None, "status": str}
    """
    lat_f, lng_f = _to_coord(lat), _to_coord(lng)
    if lat_f is None or lng_f is None:
        return {
            "cellId": None,
            "quadrant": None,
            "cityCode": None,
            "status": "Invalid Coordinates",
        }

    found = detect_city(lat_f, lng_f, city_code=city_code)
    if not found:
        return {
            "cellId": None,
            "quadrant": None,
            "cityCode": None,
            "status": "Out of Bounds (No City Found)",
        }

    code, cfg = found
    gc = cfg["grid_constants"]

    ci = _js_round((lng_f - gc["LNG_MIN"]) / gc["COL_SP"])
    is_odd = (ci % 2) != 0
    lat_adj = lat_f - (gc["ODD_OF"] if is_odd else 0.0)
    ri = _js_round((lat_adj - gc["LAT_MIN"]) / gc["ROW_SP"])

    return _cell_at(code, cfg, ci, ri)


def get_cell_id(
    lat: float | str,
    lng: float | str,
    city_code: str | None = None,
) -> str | None:
    """Shortcut returning only the cell ID string (e.g. 'BLR-NE-0412'), or None."""
    return get_cell(lat, lng, city_code=city_code)["cellId"]


def get_region(lat: float | str, lng: float | str) -> dict[str, str] | None:
    """Return {'cityCode': '080', 'regionCode': 'BLRNE'} for (lat, lng), or None."""
    found = detect_city(lat, lng)
    if not found:
        return None
    code, cfg = found
    lat_f, lng_f = float(lat), float(lng)
    for quad in cfg["quadrants"]:
        if is_point_in_polygon((lat_f, lng_f), quad["polygon"]):
            return {
                "cityCode": code,
                "regionCode": f"{cfg['prefix']}{quad['code']}",
            }
    return None


def _locate_cell(cell_id: str | None) -> tuple[str, dict[str, Any], int, int, float, float] | None:
    """Lattice position of a cell ID: (code, cfg, ci, ri, lat, lng), or None.

    The row/col in the ID rounds away the odd-column offset, so look around the
    approximate position for the hex that has this ID; an ID no hex has keeps
    the approximate position.
    """
    parsed = _parse_cell_id(cell_id)
    if not parsed:
        return None
    prefix, quad_code, row, col = parsed
    code = get_city_code_from_prefix(prefix)
    if not code:
        return None
    cfg = CITY_CONFIGS[code]
    quad = next((q for q in cfg["quadrants"] if q["code"] == quad_code), None)
    if not quad:
        return None

    gc = cfg["grid_constants"]
    approx_lat = quad["origin"]["lat"] + row * gc["ROW_SP"]
    approx_lng = quad["origin"]["lng"] + col * gc["COL_SP"]
    ci0 = _js_round((approx_lng - gc["LNG_MIN"]) / gc["COL_SP"])

    def row_in(c: int) -> int:
        return _js_round((approx_lat - (gc["ODD_OF"] if c % 2 else 0.0) - gc["LAT_MIN"]) / gc["ROW_SP"])

    for dc in (0, -1, 1):
        ci = ci0 + dc
        for dr in (0, -1, 1):
            ri = row_in(ci) + dr
            if _cell_at(code, cfg, ci, ri)["cellId"] == cell_id:
                return (code, cfg, ci, ri, *_lattice_point(gc, ci, ri))
    return code, cfg, ci0, row_in(ci0), approx_lat, approx_lng


def get_cell_center(cell_id: str | None) -> dict[str, float] | None:
    """Inverse of get_cell_id: snapped lattice centre {'lat', 'lng'}, or None."""
    at = _locate_cell(cell_id)
    if not at:
        return None
    return {"lat": _round_decimals(at[4], 6), "lng": _round_decimals(at[5], 6)}


def get_cell_polygon(cell_id: str | None) -> list[list[float]] | None:
    """Flat-top hexagon outline for a cell as [[lat, lng], ...] (6 vertices), or None."""
    center = get_cell_center(cell_id)
    code = get_city_code_from_cell(cell_id)
    if not center or not code:
        return None

    gc = CITY_CONFIGS[code]["grid_constants"]
    half_w = (gc["COL_SP"] * 2.0) / 3.0
    half_h = gc["ROW_SP"] / 2.0
    lat, lng = center["lat"], center["lng"]
    pts = (
        (lat, lng - half_w),
        (lat + half_h, lng - half_w / 2.0),
        (lat + half_h, lng + half_w / 2.0),
        (lat, lng + half_w),
        (lat - half_h, lng + half_w / 2.0),
        (lat - half_h, lng - half_w / 2.0),
    )
    return [[_round_decimals(a, 6), _round_decimals(b, 6)] for a, b in pts]


def compute_ring_count(radius_meters: float | None) -> int:
    """Convert a search radius in meters to the number of hex rings needed."""
    if not radius_meters or radius_meters <= 0:
        return 0
    return max(1, math.ceil(radius_meters / CELL_SIZE_METERS))


def get_ring_cells(cell_id: str, k: int = 1) -> list[str]:
    """Block of cells around cell_id: k columns and k rows each way, across quadrant
    borders, real cells only, cell_id first. Neighbouring columns sit half a row off,
    so they reach k and a half rows: the block is the same distance up and down.
    """
    at = _locate_cell(cell_id)
    if not at:
        return [cell_id]
    code, cfg, ci, ri = at[:4]

    up = ci % 2
    cell_ids: dict[str, None] = {cell_id: None}
    for dc in range(-k, k + 1):
        rows = range(-k, k + 1) if dc % 2 == 0 else range(up - 1 - k, up + k + 1)
        for dr in rows:
            cid = _cell_at(code, cfg, ci + dc, ri + dr)["cellId"]
            if cid:
                cell_ids[cid] = None
    return list(cell_ids)


def get_neighbor_cells(
    cell_id: str,
    rings: int = 2,
    strip_hyphens: bool = False,
) -> list[str]:
    """Geometric hex neighbors around cell_id, crossing quadrant boundaries cleanly.

    Steps on lattice positions, so cells on a city edge are never lost to rounding.
    Supports rings=0 (center only), rings=1 (center + 6), rings=2 (center + 18).
    Set strip_hyphens=True for legacy Redis key format (e.g. 'BLRNE0412').
    """
    fmt = (lambda s: s.replace("-", "")) if strip_hyphens else (lambda s: s)
    at = _locate_cell(cell_id)
    if not at:
        return [fmt(cell_id)] if cell_id else []
    code, cfg, ci, ri = at[:4]

    # (column step, row step). A neighbouring column sits half a row higher or lower.
    up = ci % 2
    down = up - 1
    steps: list[tuple[int, int]] = []
    if rings >= 1:
        steps += [(0, 1), (0, -1), (1, up), (1, down), (-1, up), (-1, down)]
    if rings >= 2:
        steps += [
            (0, 2), (0, -2), (2, 0), (-2, 0),
            (1, up + 1), (1, down - 1), (-1, up + 1), (-1, down - 1),
            (2, 1), (2, -1), (-2, 1), (-2, -1),
        ]

    ordered: dict[str, None] = {fmt(cell_id): None}
    for dc, dr in steps:
        cid = _cell_at(code, cfg, ci + dc, ri + dr)["cellId"]
        if cid:
            ordered[fmt(cid)] = None
    return list(ordered)
