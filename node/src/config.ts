import { CITIES_DATA } from "./citiesData.js";
import type { CityConfig, CitySummary } from "./types.js";

export const CITY_CONFIGS: Record<string, CityConfig> = CITIES_DATA as unknown as Record<
  string,
  CityConfig
>;

const CITY_CODE_BY_PREFIX: Record<string, string> = {};
for (const code of Object.keys(CITY_CONFIGS)) {
  CITY_CODE_BY_PREFIX[CITY_CONFIGS[code].prefix.toUpperCase()] = code;
}

/**
 * Return the city config object for an STD city code (e.g. '080'), or null.
 */
export function getCityConfig(cityCode: string | null | undefined): CityConfig | null {
  if (!cityCode) return null;
  return CITY_CONFIGS[String(cityCode)] ?? null;
}

/**
 * Return the STD city code for a 3-letter grid prefix (e.g. 'BLR' -> '080').
 */
export function getCityCodeFromPrefix(prefix: string | null | undefined): string | null {
  if (!prefix) return null;
  return CITY_CODE_BY_PREFIX[String(prefix).toUpperCase()] ?? null;
}

/**
 * Return [{ code, name, prefix, state }, ...] for all configured cities, sorted by name.
 */
export function listCities(): CitySummary[] {
  const items: CitySummary[] = Object.keys(CITY_CONFIGS).map((code) => {
    const cfg = CITY_CONFIGS[code];
    return {
      code,
      name: cfg.city_name,
      prefix: cfg.prefix,
      state: cfg.state ?? null,
    };
  });
  items.sort((a, b) => (a.name < b.name ? -1 : a.name > b.name ? 1 : 0));
  return items;
}
