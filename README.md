# routing-service

Independent MVP Routing Engine module for building hex-to-hex travel distance and duration matrices for:

- Hà Nội
- Đà Nẵng
- Hồ Chí Minh

The engine uses OSRM with OpenStreetMap data. The initial map source is Vietnam OSM PBF from Geofabrik, then each city map is extracted with its MVP service-area GeoJSON.

## Scope MVP

This phase only supports `hex -> hex` routing.

Included:

- Download Vietnam OSM PBF.
- Extract city-level PBF files with `osmium extract`.
- Build OSRM MLD datasets per city.
- Run one OSRM service per city.
- Generate H3 hex zones from city service-area polygons.
- Build `hex_route_matrix.csv` by calling OSRM Table API.
- Generate a route matrix quality report.

Not included:

- Driver-to-hex routing.
- Booking/request data.
- Dispatch logic.
- Traffic line or route geometry output.
- Simulation.
- FastAPI service.

## Architecture

```text
service-areas/*.geojson
        |
        v
generate_hex_zones.py  ->  data/input/{city}/hex_zones.csv
        |
        v
OSRM Table API         ->  data/output/{city}/hex_route_matrix.csv
        |
        v
route_quality_check.py ->  data/reports/{city}/route_quality_report.md
```

OSRM data flow:

```text
Vietnam PBF -> osmium extract -> city PBF -> osrm-extract -> osrm-partition -> osrm-customize -> osrm-routed
```

## Folder Structure

```text
routing-service/
├── configs/
├── scripts/
├── service-areas/
├── osrm-data/
├── app/
├── data/
├── notebooks/
└── tests/
```

Large map/build artifacts are ignored by git. `.gitkeep` files keep the required empty directories.

## Requirements

- Docker
- Python 3.10+
- `osmium-tool`
- `curl`
- `make`

Install `osmium-tool` on Ubuntu/Debian:

```bash
sudo apt-get update && sudo apt-get install -y osmium-tool
```

Python dependencies are intentionally light: `requests`, `pandas`, `pydantic`, `pyyaml`, `h3`, `shapely`, `pytest`.

## Setup

```bash
cd routing-service
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

On Windows PowerShell:

```powershell
cd routing-service
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run From Scratch For One City

Example for Hà Nội:

```bash
make download-source-map
make extract-city-map CITY=hanoi
make build-city-osrm CITY=hanoi
make run-city-osrm CITY=hanoi
```

Keep the OSRM terminal open. In another terminal:

```bash
make test-hanoi-route
make generate-hex-zones CITY=hanoi
make build-hex-matrix CITY=hanoi
make check-route-quality CITY=hanoi
```

Outputs:

- `data/input/hanoi/hex_zones.csv`
- `data/output/hanoi/hex_route_matrix.csv`
- `data/reports/hanoi/route_quality_report.md`

For a small matrix smoke test:

```bash
python -m app.pipelines.build_hex_route_matrix --city hanoi --limit-hex 10 --batch-size 10
```

To check size without calling OSRM:

```bash
python -m app.pipelines.build_hex_route_matrix --city hanoi --dry-run
```

## Run All Cities

Build each city first:

```bash
make extract-city-map CITY=hanoi
make build-city-osrm CITY=hanoi
make extract-city-map CITY=danang
make build-city-osrm CITY=danang
make extract-city-map CITY=hochiminh
make build-city-osrm CITY=hochiminh
```

Start all OSRM containers:

```bash
make run-all-osrm
```

Ports:

- Hà Nội: `http://127.0.0.1:5001`
- Đà Nẵng: `http://127.0.0.1:5002`
- Hồ Chí Minh: `http://127.0.0.1:5003`

## Output Contract For Simulation

Route matrix path:

```text
data/output/{city}/hex_route_matrix.csv
```

Columns:

- `source_hex_id`: H3 cell id of source hex.
- `target_hex_id`: H3 cell id of target hex.
- `distance_m`: OSRM travel distance in meters.
- `duration_s`: OSRM travel duration in seconds.
- `speed_kmh`: `distance_m / duration_s * 3.6`.
- `route_status`: `success`, `same_hex`, or `no_route`.
- `calculated_at`: UTC ISO timestamp.

`same_hex` rows are retained with zero distance/duration. Failed or unreachable OSRM pairs are retained as `no_route` with null metrics.

## Service Area Notes

The GeoJSON polygons in `service-areas/` are MVP approximations, not official administrative boundaries. They can be replaced later by production service-area polygons without changing the pipeline contract.

Coordinates:

- OSRM API uses `lon,lat`.
- GeoJSON coordinates use `[longitude, latitude]`.
- H3 Python APIs often use `lat,lng`; this project explicitly converts between orders.

## Make Targets

```bash
make download-source-map
make extract-city-map CITY=hanoi
make build-city-osrm CITY=hanoi
make run-city-osrm CITY=hanoi
make run-all-osrm
make generate-hex-zones CITY=hanoi
make build-hex-matrix CITY=hanoi
make check-route-quality CITY=hanoi
make test-hanoi-route
make test-danang-route
make test-hcm-route
make test
make clean-osrm CITY=hanoi
make clean-osrm CITY=all
```

## Testing

```bash
pytest
```

The tests mock OSRM calls, so they do not require downloaded maps or running OSRM containers.

