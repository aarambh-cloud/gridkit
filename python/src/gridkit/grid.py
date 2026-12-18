"""Pure hexagonal grid math with exact JavaScript Math.round() parity."""

from __future__ import annotations

import math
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


def _is_valid_coord(lat: float, lng: float) -> bool:
    try:
        return math.isfinite(float(lat)) and math.isfinite(float(lng))
    except (TypeError, ValueError):
        return False


def _in_bbox(lat: float, lng: float, gc: dict[str, Any]) -> bool:
    return (
        gc["LAT_MIN"] <= lat <= gc["LAT_MAX"]
        and gc["LNG_MIN"] <= lng <= gc["LNG_MAX"]
    )


def _parse_cell_id(cell_id: str | None) -> tuple[str, str, int, int] | None:
    if not cell_id or not isinstance(cell_id, str):
        return None
    parts = cell_id.split("-")
    if len(parts) < 3:
        return None
    prefix, quad_code, row_col = parts[0], parts[1], parts[2]
    if len(row_col) < 4:
        return None
    try:
        row = int(row_col[0:2], 10)
        col = int(row_col[2:4], 10)
    except ValueError:
        return None
    return prefix, quad_code, row, col


def detect_city(
    lat: float,
    lng: float,
    city_code: str | None = None,
) -> tuple[str, dict[str, Any]] | None:
    """Find (city_code, config) whose bounding box contains (lat, lng).

    If city_code is supplied, checks that city first as a fast path, then
    falls back to scanning all configured cities.
    """
    if not _is_valid_coord(lat, lng):
        return None
    lat_f = float(lat)
    lng_f = float(lng)

    if city_code is not None:
        key = str(city_code)
        cfg = CITY_CONFIGS.get(key)
        if cfg and _in_bbox(lat_f, lng_f, cfg["grid_constants"]):
            return key, cfg

    for key, cfg in CITY_CONFIGS.items():
        if _in_bbox(lat_f, lng_f, cfg["grid_constants"]):
            return key, cfg

    return None


def get_city_code(lat: float, lng: float) -> str | None:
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


def get_cell(
    lat: float,
    lng: float,
    city_code: str | None = None,
) -> dict[str, str | None]:
    """Resolve (lat, lng) to a hex cell record.

    Always null-safe; never raises on out-of-bounds coordinates.
    Returns: {"cellId": str | None, "quadrant": str | None, "cityCode": str | None, "status": str}
    """
    if not _is_valid_coord(lat, lng):
        return {
            "cellId": None,
            "quadrant": None,
            "cityCode": None,
            "status": "Invalid Coordinates",
        }
    lat_f = float(lat)
    lng_f = float(lng)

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

    clng = gc["LNG_MIN"] + ci * gc["COL_SP"]
    clat = gc["LAT_MIN"] + ri * gc["ROW_SP"] + (gc["ODD_OF"] if is_odd else 0.0)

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


def get_cell_id(
    lat: float,
    lng: float,
    city_code: str | None = None,
) -> str | None:
    """Shortcut returning only the cell ID string (e.g. 'BLR-NE-0412'), or None."""
    return get_cell(lat, lng, city_code=city_code)["cellId"]


def get_region(lat: float, lng: float) -> dict[str, str] | None:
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


def get_cell_center(cell_id: str | None) -> dict[str, float] | None:
    """Inverse of get_cell_id: snapped lattice centre {'lat', 'lng'}, or None."""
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
    ci = _js_round((approx_lng - gc["LNG_MIN"]) / gc["COL_SP"])

    for dc in (0, -1, 1):
        c = ci + dc
        is_odd = (c % 2) != 0
        clng = gc["LNG_MIN"] + c * gc["COL_SP"]
        ri = _js_round(
            (approx_lat - (gc["ODD_OF"] if is_odd else 0.0) - gc["LAT_MIN"]) / gc["ROW_SP"]
        )
        for dr in (0, -1, 1):
            clat = (
                gc["LAT_MIN"]
                + (ri + dr) * gc["ROW_SP"]
                + (gc["ODD_OF"] if is_odd else 0.0)
            )
            if get_cell_id(clat, clng, city_code=code) == cell_id:
                return {
                    "lat": _round_decimals(clat, 6),
                    "lng": _round_decimals(clng, 6),
                }

    return {
        "lat": _round_decimals(approx_lat, 6),
        "lng": _round_decimals(approx_lng, 6),
    }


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
    """Chebyshev (2k+1)x(2k+1) block of cell IDs within the same quadrant."""
    parsed = _parse_cell_id(cell_id)
    if not parsed:
        return [cell_id]
    prefix, quad_code, row, col = parsed
    code = get_city_code_from_prefix(prefix)
    if not code:
        return [cell_id]
    cfg = CITY_CONFIGS[code]
    if not any(q["code"] == quad_code for q in cfg["quadrants"]):
        return [cell_id]

    cell_ids: list[str] = []
    for dr in range(-k, k + 1):
        for dc in range(-k, k + 1):
            r = row + dr
            c = col + dc
            if r < 0 or c < 0:
                continue
            cell_ids.append(f"{prefix}-{quad_code}-{r:02d}{c:02d}")
    return cell_ids


def get_neighbor_cells(
    cell_id: str,
    rings: int = 2,
    strip_hyphens: bool = False,
) -> list[str]:
    """Geometric hex neighbors around cell_id, crossing quadrant boundaries cleanly.

    Uses the snapped true cell center (so odd-column offsets are exact).
    Supports rings=0 (center only), rings=1 (center + 6), rings=2 (center + 18).
    Set strip_hyphens=True for legacy Redis key format (e.g. 'BLRNE0412').
    """
    fmt = (lambda s: s.replace("-", "")) if strip_hyphens else (lambda s: s)
    parsed = _parse_cell_id(cell_id)
    if not parsed:
        return [fmt(cell_id)] if cell_id else []
    prefix = parsed[0]
    code = get_city_code_from_prefix(prefix)
    if not code:
        return [fmt(cell_id)]

    center = get_cell_center(cell_id)
    if not center:
        return [fmt(cell_id)]

    gc = CITY_CONFIGS[code]["grid_constants"]
    clat, clng = center["lat"], center["lng"]
    col_sp, row_sp, odd_of = gc["COL_SP"], gc["ROW_SP"], gc["ODD_OF"]

    offsets: list[tuple[float, float]] = []
    if rings >= 1:
        offsets.extend([
            (row_sp, 0.0),
            (-row_sp, 0.0),
            (odd_of, col_sp),
            (-odd_of, col_sp),
            (odd_of, -col_sp),
            (-odd_of, -col_sp),
        ])
    if rings >= 2:
        row15 = row_sp + odd_of
        col2 = col_sp * 2.0
        row2 = row_sp * 2.0
        offsets.extend([
            (row2, 0.0),
            (-row2, 0.0),
            (0.0, col2),
            (0.0, -col2),
            (row15, col_sp),
            (-row15, col_sp),
            (row15, -col_sp),
            (-row15, -col_sp),
            (row_sp, col2),
            (-row_sp, col2),
            (row_sp, -col2),
            (-row_sp, -col2),
        ])

    ordered: list[str] = [fmt(cell_id)]
    seen: set[str] = {ordered[0]}
    for dlat, dlng in offsets:
        res = get_cell(clat + dlat, clng + dlng, city_code=code)
        if res["status"] == "Success" and res["cellId"]:
            cid = fmt(res["cellId"])
            if cid not in seen:
                seen.add(cid)
                ordered.append(cid)
    return ordered
