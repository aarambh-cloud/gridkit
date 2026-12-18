"""Pure hexagonal spatial grid library (placeholder name: gridkit)."""

from .config import CITY_CONFIGS, get_city_code_from_prefix, get_city_config, list_cities
from .grid import (
    CELL_SIZE_METERS,
    METERS_PER_DEGREE_LAT,
    compute_ring_count,
    detect_city,
    get_cell,
    get_cell_center,
    get_cell_id,
    get_cell_polygon,
    get_city_code,
    get_city_code_from_cell,
    get_neighbor_cells,
    get_region,
    get_ring_cells,
    is_point_in_polygon,
)

__all__ = [
    "CITY_CONFIGS",
    "METERS_PER_DEGREE_LAT",
    "CELL_SIZE_METERS",
    "get_city_config",
    "get_city_code_from_prefix",
    "list_cities",
    "detect_city",
    "get_city_code",
    "get_city_code_from_cell",
    "is_point_in_polygon",
    "get_region",
    "get_cell",
    "get_cell_id",
    "get_cell_center",
    "get_cell_polygon",
    "compute_ring_count",
    "get_ring_cells",
    "get_neighbor_cells",
]

__version__ = "0.1.0"
