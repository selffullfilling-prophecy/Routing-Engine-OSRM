from __future__ import annotations

from pathlib import Path

from app.config import get_city_config, get_city_osrm_base_url, resolve_project_path


class CityService:
    def __init__(self, city: str) -> None:
        self.city = city
        self.config = get_city_config(city)

    @property
    def osrm_base_url(self) -> str:
        return get_city_osrm_base_url(self.city)

    @property
    def hex_input_path(self) -> Path:
        return resolve_project_path(self.config["hex_input_path"])

    @property
    def matrix_output_path(self) -> Path:
        return resolve_project_path(self.config["matrix_output_path"])

    @property
    def report_output_path(self) -> Path:
        return resolve_project_path(self.config["report_output_path"])

    @property
    def service_area_path(self) -> Path:
        return resolve_project_path(self.config["service_area_path"])

