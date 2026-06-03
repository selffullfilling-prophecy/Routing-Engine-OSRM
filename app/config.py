from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

PROJECT_ROOT = Path(__file__).resolve().parents[1]
VALID_CITIES = {"hanoi", "danang", "hochiminh"}


def _resolve_path(path: str | Path) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return PROJECT_ROOT / candidate


def load_yaml(path: str) -> dict[str, Any]:
    config_path = _resolve_path(path)
    if not config_path.exists():
        raise FileNotFoundError(f"Config file not found: {config_path}")
    with config_path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)
    if not isinstance(data, dict):
        raise ValueError(f"Config file is empty or invalid: {config_path}")
    return data


def get_osrm_config() -> dict[str, Any]:
    data = load_yaml("configs/osrm.yaml")
    if "osrm" not in data:
        raise KeyError("Missing required 'osrm' section in configs/osrm.yaml")
    return data


def get_cities_config() -> dict[str, Any]:
    data = load_yaml("configs/cities.yaml")
    cities = data.get("cities")
    if not isinstance(cities, dict):
        raise KeyError("Missing required 'cities' section in configs/cities.yaml")
    missing = VALID_CITIES - set(cities)
    if missing:
        raise KeyError(f"Missing city config(s): {', '.join(sorted(missing))}")
    return cities


def get_city_config(city: str) -> dict[str, Any]:
    if city not in VALID_CITIES:
        raise ValueError(f"Invalid city '{city}'. Expected one of: {', '.join(sorted(VALID_CITIES))}")
    cities = get_cities_config()
    config = cities.get(city)
    if not isinstance(config, dict):
        raise KeyError(f"Missing config for city: {city}")
    required_keys = {
        "name",
        "slug",
        "osrm_port",
        "service_area_path",
        "raw_map_path",
        "osrm_build_dir",
        "osrm_base_path",
        "hex_input_path",
        "matrix_output_path",
        "report_output_path",
    }
    missing = required_keys - set(config)
    if missing:
        raise KeyError(f"City '{city}' is missing config keys: {', '.join(sorted(missing))}")
    return config


def get_city_osrm_base_url(city: str) -> str:
    osrm_config = get_osrm_config().get("osrm", {})
    host = osrm_config.get("default_host")
    if not host:
        raise KeyError("Missing osrm.default_host in configs/osrm.yaml")
    city_config = get_city_config(city)
    port = city_config.get("osrm_port")
    if not port:
        raise KeyError(f"Missing osrm_port for city: {city}")
    return f"http://{host}:{port}"


def resolve_project_path(path: str | Path) -> Path:
    return _resolve_path(path)

