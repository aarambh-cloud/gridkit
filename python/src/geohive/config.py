"""City grid configuration loader backed by the bundled cities.json."""

from __future__ import annotations

import json
from importlib import resources
from typing import Any


def _load_city_configs() -> dict[str, dict[str, Any]]:
    data_file = resources.files("geohive").joinpath("cities.json")
    return json.loads(data_file.read_text(encoding="utf-8"))


CITY_CONFIGS: dict[str, dict[str, Any]] = _load_city_configs()

_CITY_CODE_BY_PREFIX: dict[str, str] = {
    cfg["prefix"]: code for code, cfg in CITY_CONFIGS.items()
}


def get_city_config(city_code: str | None) -> dict[str, Any] | None:
    """Return the city config dict for an STD city code (e.g. '080'), or None."""
    if not city_code:
        return None
    return CITY_CONFIGS.get(str(city_code))


def get_city_code_from_prefix(prefix: str | None) -> str | None:
    """Return the STD city code for a 3-letter grid prefix (e.g. 'BLR' -> '080')."""
    if not prefix:
        return None
    return _CITY_CODE_BY_PREFIX.get(str(prefix).upper())


def list_cities() -> list[dict[str, Any]]:
    """Return [{code, name, prefix, state}, ...] for all configured cities, sorted by name."""
    items = [
        {
            "code": code,
            "name": cfg["city_name"],
            "prefix": cfg["prefix"],
            "state": cfg.get("state"),
        }
        for code, cfg in CITY_CONFIGS.items()
    ]
    items.sort(key=lambda c: c["name"])
    return items
