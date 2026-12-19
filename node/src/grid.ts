import { CITY_CONFIGS, getCityCodeFromPrefix } from "./config.js";
import type { CellResult, CityConfig, Coord, GridConstants, LatLng, RegionResult } from "./types.js";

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

const DECIMAL_TEXT = /^[ \t\r\n]*[+-]?([0-9]+\.?[0-9]*|\.[0-9]+)([eE][+-]?[0-9]+)?[ \t\r\n]*$/;

/** A finite number, or plain decimal text such as "12.97", as a number; anything else is null. */
function toCoord(x: unknown): number | null {
  const n = typeof x === "string" && DECIMAL_TEXT.test(x) ? Number(x) : x;
  return typeof n === "number" && Number.isFinite(n) ? n : null;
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
  lat: Coord,
  lng: Coord,
  cityCode?: string | null
): [string, CityConfig] | null {
  const la = toCoord(lat);
  const ln = toCoord(lng);
  if (la === null || ln === null) return null;

  if (cityCode !== null && cityCode !== undefined && cityCode !== "") {
    const key = String(cityCode);
    const cfg = CITY_CONFIGS[key];
    if (cfg && inBbox(la, ln, cfg.grid_constants)) {
      return [key, cfg];
    }
  }

  for (const key of Object.keys(CITY_CONFIGS)) {
    const cfg = CITY_CONFIGS[key];
    if (inBbox(la, ln, cfg.grid_constants)) {
      return [key, cfg];
    }
  }

  return null;
}

/**
 * Return the STD city code (e.g. '080') containing (lat, lng), or null.
 */
export function getCityCode(lat: Coord, lng: Coord): string | null {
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

/** Centre of the hex at lattice column ci, row ri. */
function latticePoint(gc: GridConstants, ci: number, ri: number): [number, number] {
  return [
    gc.LAT_MIN + ri * gc.ROW_SP + (ci % 2 !== 0 ? gc.ODD_OF : 0.0),
    gc.LNG_MIN + ci * gc.COL_SP,
  ];
}

/** Cell record of the hex at lattice column ci, row ri of a city. */
function cellAt(code: string, cfg: CityConfig, ci: number, ri: number): CellResult {
  const gc = cfg.grid_constants;
  const [clat, clng] = latticePoint(gc, ci, ri);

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
 * Resolve (lat, lng) to a hex cell record.
 *
 * Always null-safe; never throws. Coordinates may be numbers or plain decimal text ("12.97").
 * Returns: { cellId, quadrant, cityCode, status }
 */
export function getCell(
  lat: Coord,
  lng: Coord,
  cityCode?: string | null
): CellResult {
  const la = toCoord(lat);
  const ln = toCoord(lng);
  if (la === null || ln === null) {
    return {
      cellId: null,
      quadrant: null,
      cityCode: null,
      status: "Invalid Coordinates",
    };
  }

  const found = detectCity(la, ln, cityCode);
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

  const ci = jsRound((ln - gc.LNG_MIN) / gc.COL_SP);
  const isOdd = ci % 2 !== 0;
  const latAdj = la - (isOdd ? gc.ODD_OF : 0.0);
  const ri = jsRound((latAdj - gc.LAT_MIN) / gc.ROW_SP);

  return cellAt(code, cfg, ci, ri);
}

/**
 * Shortcut returning only the cell ID string (e.g. 'BLR-NE-0412'), or null.
 */
export function getCellId(
  lat: Coord,
  lng: Coord,
  cityCode?: string | null
): string | null {
  return getCell(lat, lng, cityCode).cellId;
}

/**
 * Return { cityCode: '080', regionCode: 'BLRNE' } for (lat, lng), or null.
 */
export function getRegion(lat: Coord, lng: Coord): RegionResult | null {
  const found = detectCity(lat, lng);
  if (!found) return null;
  const [code, cfg] = found;
  for (const quad of cfg.quadrants) {
    if (isPointInPolygon([Number(lat), Number(lng)], quad.polygon)) {
      return {
        cityCode: code,
        regionCode: `${cfg.prefix}${quad.code}`,
      };
    }
  }
  return null;
}

/**
 * Lattice position of a cell ID. The row/col in the ID rounds away the odd-column
 * offset, so look around the approximate position for the hex that has this ID;
 * an ID no hex has keeps the approximate position.
 */
function locateCell(
  cellId: string | null | undefined
): { code: string; cfg: CityConfig; ci: number; ri: number; lat: number; lng: number } | null {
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
  const ci0 = jsRound((approxLng - gc.LNG_MIN) / gc.COL_SP);
  const rowIn = (c: number) =>
    jsRound((approxLat - (c % 2 !== 0 ? gc.ODD_OF : 0.0) - gc.LAT_MIN) / gc.ROW_SP);

  for (const dc of [0, -1, 1]) {
    const ci = ci0 + dc;
    for (const dr of [0, -1, 1]) {
      const ri = rowIn(ci) + dr;
      if (cellAt(code, cfg, ci, ri).cellId === cellId) {
        const [lat, lng] = latticePoint(gc, ci, ri);
        return { code, cfg, ci, ri, lat, lng };
      }
    }
  }
  return { code, cfg, ci: ci0, ri: rowIn(ci0), lat: approxLat, lng: approxLng };
}

/**
 * Inverse of getCellId: snapped lattice centre { lat, lng }, or null.
 */
export function getCellCenter(cellId: string | null | undefined): LatLng | null {
  const at = locateCell(cellId);
  return at && { lat: roundDecimals(at.lat, 6), lng: roundDecimals(at.lng, 6) };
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
 * Block of cells around cellId: k columns and k rows each way, across quadrant
 * borders, real cells only, cellId first. Neighbouring columns sit half a row off,
 * so they reach k and a half rows: the block is the same distance up and down.
 */
export function getRingCells(cellId: string, k = 1): string[] {
  const at = locateCell(cellId);
  if (!at) return [cellId];
  const { code, cfg, ci, ri } = at;

  const up = ci % 2 !== 0 ? 1 : 0;
  const cellIds = new Set<string>([cellId]);
  for (let dc = -k; dc <= k; dc++) {
    const sameHeight = dc % 2 === 0;
    const from = sameHeight ? -k : up - 1 - k;
    const to = sameHeight ? k : up + k;
    for (let dr = from; dr <= to; dr++) {
      const id = cellAt(code, cfg, ci + dc, ri + dr).cellId;
      if (id) cellIds.add(id);
    }
  }
  return [...cellIds];
}

/**
 * Geometric hex neighbors around cellId, crossing quadrant boundaries cleanly.
 *
 * Steps on lattice positions, so cells on a city edge are never lost to rounding.
 * Supports rings=0 (center only), rings=1 (center + 6), rings=2 (center + 18).
 * Set stripHyphens=true for legacy Redis key format (e.g. 'BLRNE0412').
 */
export function getNeighborCells(
  cellId: string,
  rings = 2,
  stripHyphens = false
): string[] {
  const fmt = stripHyphens ? (s: string) => s.replace(/-/g, "") : (s: string) => s;
  const at = locateCell(cellId);
  if (!at) return cellId ? [fmt(cellId)] : [];
  const { code, cfg, ci, ri } = at;

  // [column step, row step]. A neighbouring column sits half a row higher or lower.
  const up = ci % 2 !== 0 ? 1 : 0;
  const down = up - 1;
  const steps: Array<[number, number]> = [];
  if (rings >= 1) {
    steps.push([0, 1], [0, -1], [1, up], [1, down], [-1, up], [-1, down]);
  }
  if (rings >= 2) {
    steps.push(
      [0, 2],
      [0, -2],
      [2, 0],
      [-2, 0],
      [1, up + 1],
      [1, down - 1],
      [-1, up + 1],
      [-1, down - 1],
      [2, 1],
      [2, -1],
      [-2, 1],
      [-2, -1]
    );
  }

  const ordered = new Set<string>([fmt(cellId)]);
  for (const [dc, dr] of steps) {
    const id = cellAt(code, cfg, ci + dc, ri + dr).cellId;
    if (id) ordered.add(fmt(id));
  }
  return [...ordered];
}
