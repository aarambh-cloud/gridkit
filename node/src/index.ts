export {
  CITY_CONFIGS,
  getCityCodeFromPrefix,
  getCityConfig,
  listCities,
} from "./config.js";

export {
  CELL_SIZE_METERS,
  METERS_PER_DEGREE_LAT,
  computeRingCount,
  detectCity,
  getCell,
  getCellCenter,
  getCellId,
  getCellPolygon,
  getCityCode,
  getCityCodeFromCell,
  getNeighborCells,
  getRegion,
  getRingCells,
  isPointInPolygon,
} from "./grid.js";

export type {
  CellResult,
  CityConfig,
  CitySummary,
  Coord,
  GridConstants,
  LatLng,
  QuadrantConfig,
  RegionResult,
  VisualBarrier,
} from "./types.js";

export const VERSION = "0.3.0";
