import { CITY_CONFIGS, getCityCodeFromPrefix } from "./config.js";
import type { CellResult, CityConfig, GridConstants, LatLng, RegionResult } from "./types.js";

export const METERS_PER_DEGREE_LAT = 111320.0;

// ROW_SP is identical across every city in CITY_CONFIGS.
const firstCityKey = Object.keys(CITY_CONFIGS)[0];
const SAMPLE_ROW_SP = CITY_CONFIGS[firstCityKey].grid_constants.ROW_SP;
export const CELL_SIZE_METERS = SAMPLE_ROW_SP * METERS_PER_DEGREE_LAT;

function jsRound(x: number): number {
  if (!Number.isFinite(x)) {
    throw new RangeError(`Expected finite number, got ${String(x)}`);
  }
  const r = Math.round(x);
  return r === 0 ? 0 : r;
}

function roundDecimals(x: number, decimals = 6): number {
  const scale = 10 ** decimals;
  const r = jsRound(x * scale) / scale;
  return r === 0 ? 0 : r;
}

function isValidCoord(lat: number, lng: number): boolean {
  return typeof lat === "number" && typeof lng === "number" && Number.isFinite(lat) && Number.isFinite(lng);
}

function inBbox(lat: number, lng: number, gc: GridConstants): boolean {
  return lat >= gc.LAT_MIN && lat <= gc.LAT_MAX && lng >= gc.LNG_MIN && lng <= gc.LNG_MAX;
}

function parseCellId(cellId: string | null | undefined): [string, string, number, number] | null {
  if (!cellId || typeof cellId !== "string") return null;
  const parts = cellId.split("-");
  if (parts.length < 3) return null;
  const prefix = parts[0];
  const quadCode = parts[1];
  const rowCol = parts[2];
  if (rowCol.length < 4) return null;
  const rowStr = rowCol.slice(0, 2);
  const colStr = rowCol.slice(2, 4);
  if (!/^\d{2}$/.test(rowStr) || !/^\d{2}$/.test(colStr)) return null;
  const row = parseInt(rowStr, 10);
  const col = parseInt(colStr, 10);
  return [prefix, quadCode, row, col];
}

function pad2(n: number): string {
  return String(n).padStart(2, "0");
}

/**
 * Find [cityCode, config] whose bounding box contains (lat, lng).
 *
 * If cityCode is supplied, checks that city first as a fast path, then
 * falls back to scanning all configured cities.
 */
export function detectCity(
  lat: number,
  lng: number,
  cityCode?: string | null
): [string, CityConfig] | null {
  if (!isValidCoord(lat, lng)) return null;

  if (cityCode !== null && cityCode !== undefined && cityCode !== "") {
    const key = String(cityCode);
    const cfg = CITY_CONFIGS[key];
    if (cfg && inBbox(lat, lng, cfg.grid_constants)) {
      return [key, cfg];
    }
  }

  for (const key of Object.keys(CITY_CONFIGS)) {
    const cfg = CITY_CONFIGS[key];
    if (inBbox(lat, lng, cfg.grid_constants)) {
      return [key, cfg];
    }
  }

  return null;
}

/**
 * Return the STD city code (e.g. '080') containing (lat, lng), or null.
 */
export function getCityCode(lat: number, lng: number): string | null {
  const found = detectCity(lat, lng);
  return found ? found[0] : null;
}

/**
 * Return the STD city code encoded in a cell ID prefix (e.g. 'BLR-NE-0412' -> '080').
 */
export function getCityCodeFromCell(cellId: string | null | undefined): string | null {
  if (!cellId || typeof cellId !== "string") return null;
  const idx = cellId.indexOf("-");
  const prefix = idx === -1 ? cellId : cellId.slice(0, idx);
  return getCityCodeFromPrefix(prefix);
}

/**
 * Ray-casting check for whether point [lat, lng] lies inside polygon.
 */
export function isPointInPolygon(
  point: ReadonlyArray<number>,
  polygon: ReadonlyArray<ReadonlyArray<number>>
): boolean {
  if (point.length < 2) return false;
  const y = point[0];
  const x = point[1];
  let inside = false;
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const pi = polygon[i];
    const pj = polygon[j];
    if (pi && pj && pi.length >= 2 && pj.length >= 2) {
      const yi = pi[0];
      const xi = pi[1];
      const yj = pj[0];
      const xj = pj[1];
      const intersect = (yi > y !== yj > y) && (x < ((xj - xi) * (y - yi)) / (yj - yi) + xi);
      if (intersect) inside = !inside;
    }
  }
  return inside;
}

/**
 * Resolve (lat, lng) to a hex cell record.
 *
 * Always null-safe; never throws on out-of-bounds coordinates.
 * Returns: { cellId, quadrant, cityCode, status }
 */
export function getCell(
  lat: number,
  lng: number,
  cityCode?: string | null
): CellResult {
  if (!isValidCoord(lat, lng)) {
    return {
      cellId: null,
      quadrant: null,
      cityCode: null,
      status: "Invalid Coordinates",
    };
  }

  const found = detectCity(lat, lng, cityCode);
  if (!found) {
    return {
      cellId: null,
      quadrant: null,
      cityCode: null,
      status: "Out of Bounds (No City Found)",
    };
  }

  const [code, cfg] = found;
  const gc = cfg.grid_constants;

  const ci = jsRound((lng - gc.LNG_MIN) / gc.COL_SP);
  const isOdd = ci % 2 !== 0;
  const latAdj = lat - (isOdd ? gc.ODD_OF : 0.0);
  const ri = jsRound((latAdj - gc.LAT_MIN) / gc.ROW_SP);

  const clng = gc.LNG_MIN + ci * gc.COL_SP;
  const clat = gc.LAT_MIN + ri * gc.ROW_SP + (isOdd ? gc.ODD_OF : 0.0);

  if (!inBbox(clat, clng, gc)) {
    return {
      cellId: null,
      quadrant: `${cfg.prefix}-U`,
      cityCode: code,
      status: `Out of Bounds (${cfg.city_name} Limits)`,
    };
  }

  let matchedQuad = null;
  for (const quad of cfg.quadrants) {
    if (isPointInPolygon([clat, clng], quad.polygon)) {
      matchedQuad = quad;
      break;
    }
  }

  if (matchedQuad === null) {
    return {
      cellId: null,
      quadrant: `${cfg.prefix}U`,
      cityCode: code,
      status: "Invalid Quadrant (Ocean/Outskirts)",
    };
  }

  const origin = matchedQuad.origin;
  const qRow = Math.max(0, jsRound((clat - origin.lat) / gc.ROW_SP));
  const qCol = Math.max(0, jsRound((clng - origin.lng) / gc.COL_SP));

  const cellId = `${cfg.prefix}-${matchedQuad.code}-${pad2(qRow)}${pad2(qCol)}`;
  return {
    cellId,
    quadrant: `${cfg.prefix}${matchedQuad.code}`,
    cityCode: code,
    status: "Success",
  };
}

/**
 * Shortcut returning only the cell ID string (e.g. 'BLR-NE-0412'), or null.
 */
export function getCellId(
  lat: number,
  lng: number,
  cityCode?: string | null
): string | null {
  return getCell(lat, lng, cityCode).cellId;
}

/**
 * Return { cityCode: '080', regionCode: 'BLRNE' } for (lat, lng), or null.
 */
export function getRegion(lat: number, lng: number): RegionResult | null {
  const found = detectCity(lat, lng);
  if (!found) return null;
  const [code, cfg] = found;
  for (const quad of cfg.quadrants) {
    if (isPointInPolygon([lat, lng], quad.polygon)) {
      return {
        cityCode: code,
        regionCode: `${cfg.prefix}${quad.code}`,
      };
    }
  }
  return null;
}

/**
 * Inverse of getCellId: snapped lattice centre { lat, lng }, or null.
 */
export function getCellCenter(cellId: string | null | undefined): LatLng | null {
  const parsed = parseCellId(cellId);
  if (!parsed) return null;
  const [prefix, quadCode, row, col] = parsed;
  const code = getCityCodeFromPrefix(prefix);
  if (!code) return null;
  const cfg = CITY_CONFIGS[code];
  const quad = cfg.quadrants.find((q) => q.code === quadCode);
  if (!quad) return null;

  const gc = cfg.grid_constants;
  const approxLat = quad.origin.lat + row * gc.ROW_SP;
  const approxLng = quad.origin.lng + col * gc.COL_SP;
  const ci = jsRound((approxLng - gc.LNG_MIN) / gc.COL_SP);

  for (const dc of [0, -1, 1]) {
    const c = ci + dc;
    const isOdd = c % 2 !== 0;
    const clng = gc.LNG_MIN + c * gc.COL_SP;
    const ri = jsRound((approxLat - (isOdd ? gc.ODD_OF : 0.0) - gc.LAT_MIN) / gc.ROW_SP);
    for (const dr of [0, -1, 1]) {
      const clat = gc.LAT_MIN + (ri + dr) * gc.ROW_SP + (isOdd ? gc.ODD_OF : 0.0);
      if (getCellId(clat, clng, code) === cellId) {
        return {
          lat: roundDecimals(clat, 6),
          lng: roundDecimals(clng, 6),
        };
      }
    }
  }

  return {
    lat: roundDecimals(approxLat, 6),
    lng: roundDecimals(approxLng, 6),
  };
}

/**
 * Flat-top hexagon outline for a cell as [[lat, lng], ...] (6 vertices), or null.
 */
export function getCellPolygon(cellId: string | null | undefined): Array<[number, number]> | null {
  const center = getCellCenter(cellId);
  const code = getCityCodeFromCell(cellId);
  if (!center || !code) return null;

  const gc = CITY_CONFIGS[code].grid_constants;
  const halfW = (gc.COL_SP * 2.0) / 3.0;
  const halfH = gc.ROW_SP / 2.0;
  const { lat, lng } = center;
  const pts: Array<[number, number]> = [
    [lat, lng - halfW],
    [lat + halfH, lng - halfW / 2.0],
    [lat + halfH, lng + halfW / 2.0],
    [lat, lng + halfW],
    [lat - halfH, lng + halfW / 2.0],
    [lat - halfH, lng - halfW / 2.0],
  ];
  return pts.map(([a, b]) => [roundDecimals(a, 6), roundDecimals(b, 6)]);
}

/**
 * Convert a search radius in meters to the number of hex rings needed.
 */
export function computeRingCount(radiusMeters: number | null | undefined): number {
  if (!radiusMeters || radiusMeters <= 0) return 0;
  return Math.max(1, Math.ceil(radiusMeters / CELL_SIZE_METERS));
}

/**
 * Chebyshev (2k+1)x(2k+1) block of cell IDs within the same quadrant.
 */
export function getRingCells(cellId: string, k = 1): string[] {
  const parsed = parseCellId(cellId);
  if (!parsed) return [cellId];
  const [prefix, quadCode, row, col] = parsed;
  const code = getCityCodeFromPrefix(prefix);
  if (!code) return [cellId];
  const cfg = CITY_CONFIGS[code];
  if (!cfg.quadrants.some((q) => q.code === quadCode)) return [cellId];

  const cellIds: string[] = [];
  for (let dr = -k; dr <= k; dr++) {
    for (let dc = -k; dc <= k; dc++) {
      const r = row + dr;
      const c = col + dc;
      if (r < 0 || c < 0) continue;
      cellIds.push(`${prefix}-${quadCode}-${pad2(r)}${pad2(c)}`);
    }
  }
  return cellIds;
}

/**
 * Geometric hex neighbors around cellId, crossing quadrant boundaries cleanly.
 *
 * Uses the snapped true cell center (so odd-column offsets are exact).
 * Supports rings=0 (center only), rings=1 (center + 6), rings=2 (center + 18).
 * Set stripHyphens=true for legacy Redis key format (e.g. 'BLRNE0412').
 */
export function getNeighborCells(
  cellId: string,
  rings = 2,
  stripHyphens = false
): string[] {
  const fmt = stripHyphens ? (s: string) => s.replace(/-/g, "") : (s: string) => s;
  const parsed = parseCellId(cellId);
  if (!parsed) return cellId ? [fmt(cellId)] : [];
  const prefix = parsed[0];
  const code = getCityCodeFromPrefix(prefix);
  if (!code) return [fmt(cellId)];

  const center = getCellCenter(cellId);
  if (!center) return [fmt(cellId)];

  const gc = CITY_CONFIGS[code].grid_constants;
  const clat = center.lat;
  const clng = center.lng;
  const colSp = gc.COL_SP;
  const rowSp = gc.ROW_SP;
  const oddOf = gc.ODD_OF;

  const offsets: Array<[number, number]> = [];
  if (rings >= 1) {
    offsets.push(
      [rowSp, 0.0],
      [-rowSp, 0.0],
      [oddOf, colSp],
      [-oddOf, colSp],
      [oddOf, -colSp],
      [-oddOf, -colSp]
    );
  }
  if (rings >= 2) {
    const row15 = rowSp + oddOf;
    const col2 = colSp * 2.0;
    const row2 = rowSp * 2.0;
    offsets.push(
      [row2, 0.0],
      [-row2, 0.0],
      [0.0, col2],
      [0.0, -col2],
      [row15, colSp],
      [-row15, colSp],
      [row15, -colSp],
      [-row15, -colSp],
      [rowSp, col2],
      [-rowSp, col2],
      [rowSp, -col2],
      [-rowSp, -col2]
    );
  }

  const ordered: string[] = [fmt(cellId)];
  const seen = new Set<string>(ordered);
  for (const [dlat, dlng] of offsets) {
    const res = getCell(clat + dlat, clng + dlng, code);
    if (res.status === "Success" && res.cellId) {
      const cid = fmt(res.cellId);
      if (!seen.has(cid)) {
        seen.add(cid);
        ordered.push(cid);
      }
    }
  }
  return ordered;
}
