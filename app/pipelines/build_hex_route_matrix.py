from __future__ import annotations

import argparse

from app.clients.osrm_client import OSRMClient
from app.config import get_osrm_config
from app.services.city_service import CityService
from app.services.matrix_service import MatrixService


def main() -> None:
    parser = argparse.ArgumentParser(description="Build hex-to-hex OSRM route matrix.")
    parser.add_argument("--city", required=True, choices=["hanoi", "danang", "hochiminh"])
    parser.add_argument("--limit-hex", type=int, default=None)
    parser.add_argument("--batch-size", type=int, default=None)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    city_service = CityService(args.city)
    osrm_config = get_osrm_config().get("osrm", {})
    batch_size = args.batch_size or int(osrm_config.get("batch_size", 50))
    timeout_seconds = int(osrm_config.get("request_timeout_seconds", 30))

    hex_zones = MatrixService.load_hex_zones(city_service.hex_input_path, limit_hex=args.limit_hex)
    expected_rows = len(hex_zones) * len(hex_zones)
    print(f"city={args.city}")
    print(f"number_of_hex={len(hex_zones)}")
    print(f"expected_rows={expected_rows}")

    if args.dry_run:
        print("dry_run=true; OSRM was not called.")
        return

    client = OSRMClient(city_service.osrm_base_url, timeout_seconds=timeout_seconds)
    service = MatrixService(client, batch_size=batch_size)
    matrix = service.build_matrix(hex_zones)

    city_service.matrix_output_path.parent.mkdir(parents=True, exist_ok=True)
    matrix.to_csv(city_service.matrix_output_path, index=False)
    counts = matrix["route_status"].value_counts().to_dict()
    print(f"output_path={city_service.matrix_output_path}")
    print(f"success={counts.get('success', 0)}")
    print(f"no_route={counts.get('no_route', 0)}")
    print(f"same_hex={counts.get('same_hex', 0)}")


if __name__ == "__main__":
    main()

