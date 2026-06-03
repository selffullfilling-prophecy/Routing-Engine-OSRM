from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

import h3
import pandas as pd
from shapely.geometry import Polygon, shape

from app.config import get_osrm_config
from app.services.city_service import CityService


def _polygon_to_cells(geometry: Polygon, resolution: int) -> set[str]:
    exterior_lat_lng = [(lat, lon) for lon, lat in geometry.exterior.coords]
    holes_lat_lng = [[(lat, lon) for lon, lat in ring.coords] for ring in geometry.interiors]

    if hasattr(h3, "LatLngPoly") and hasattr(h3, "polygon_to_cells"):
        polygon = h3.LatLngPoly(exterior_lat_lng, *holes_lat_lng)
        return set(h3.polygon_to_cells(polygon, resolution))

    if hasattr(h3, "polyfill"):
        geojson_geometry = {
            "type": "Polygon",
            "coordinates": [
                [(lon, lat) for lon, lat in geometry.exterior.coords],
                *[[(lon, lat) for lon, lat in ring.coords] for ring in geometry.interiors],
            ],
        }
        return set(h3.polyfill(geojson_geometry, resolution, geo_json_conformant=True))

    raise RuntimeError("Unsupported h3 package version: missing polygon_to_cells/polyfill")


def _cell_to_lat_lng(cell: str) -> tuple[float, float]:
    if hasattr(h3, "cell_to_latlng"):
        lat, lon = h3.cell_to_latlng(cell)
        return float(lat), float(lon)
    if hasattr(h3, "h3_to_geo"):
        lat, lon = h3.h3_to_geo(cell)
        return float(lat), float(lon)
    raise RuntimeError("Unsupported h3 package version: missing cell_to_latlng/h3_to_geo")


def load_service_area(path: Path) -> Polygon:
    with path.open("r", encoding="utf-8") as file:
        geojson: dict[str, Any] = json.load(file)

    features = geojson.get("features") or []
    if len(features) != 1:
        raise ValueError(f"Expected exactly one Feature in service area GeoJSON: {path}")

    geometry = shape(features[0]["geometry"])
    if geometry.geom_type != "Polygon":
        raise ValueError(f"Only simple Polygon service areas are supported. Got: {geometry.geom_type}")
    return geometry


def generate_hex_zones(city: str) -> pd.DataFrame:
    city_service = CityService(city)
    osrm_config = get_osrm_config()
    resolution = int(osrm_config.get("hex", {}).get("h3_resolution", 8))
    geometry = load_service_area(city_service.service_area_path)
    cells = sorted(_polygon_to_cells(geometry, resolution))

    rows = []
    for cell in cells:
        lat, lon = _cell_to_lat_lng(cell)
        rows.append(
            {
                "hex_id": cell,
                "center_lat": lat,
                "center_lon": lon,
                "city": city,
                "h3_resolution": resolution,
            }
        )
    return pd.DataFrame(rows, columns=["hex_id", "center_lat", "center_lon", "city", "h3_resolution"])


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate H3 hex zones from a city service area.")
    parser.add_argument("--city", required=True, choices=["hanoi", "danang", "hochiminh"])
    args = parser.parse_args()

    city_service = CityService(args.city)
    df = generate_hex_zones(args.city)
    if len(df) > 10000:
        print(f"WARNING: generated {len(df)} hexes. Matrix size will be {len(df) * len(df)} rows.")

    city_service.hex_input_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(city_service.hex_input_path, index=False)
    print(f"Generated {len(df)} hex zones for {args.city}")
    print(f"Wrote {city_service.hex_input_path}")


if __name__ == "__main__":
    main()

