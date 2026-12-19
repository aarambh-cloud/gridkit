/** A coordinate: a number, or plain decimal text such as "12.97". */
export type Coord = number | string;

export interface LatLng {
  lat: number;
  lng: number;
}

export interface GridConstants {
  COL_SP: number;
  ROW_SP: number;
  ODD_OF: number;
  LAT_MIN: number;
  LAT_MAX: number;
  LNG_MIN: number;
  LNG_MAX: number;
  S_LAT?: number;
  S_LNG?: number;
}

export interface QuadrantConfig {
  code: string;
  name?: string;
  origin: LatLng;
  polygon: Array<[number, number]>;
}

export interface VisualBarrier {
  name: string;
  color: string;
  weight: number;
  dashArray: string;
  coords: Array<[number, number]>;
}

export interface CityConfig {
  city_name: string;
  prefix: string;
  state?: string;
  grid_constants: GridConstants;
  quadrants: QuadrantConfig[];
  visual_barriers?: VisualBarrier[];
}

export interface CitySummary {
  code: string;
  name: string;
  prefix: string;
  state: string | null;
}

export interface CellResult {
  cellId: string | null;
  quadrant: string | null;
  cityCode: string | null;
  status: string;
}

export interface RegionResult {
  cityCode: string;
  regionCode: string;
}
