CITY ?=
PYTHON ?= python

.PHONY: download-source-map extract-city-map build-city-osrm run-city-osrm run-all-osrm generate-hex-zones build-hex-matrix check-route-quality test-hanoi-route test-danang-route test-hcm-route test clean-osrm require-city

require-city:
	@if [ -z "$(CITY)" ]; then echo "CITY is required. Example: make $@ CITY=hanoi"; exit 1; fi

download-source-map:
	@bash scripts/download_source_map.sh

extract-city-map: require-city
	@bash scripts/extract_city_map.sh $(CITY)

build-city-osrm: require-city
	@bash scripts/build_city_osrm.sh $(CITY)

run-city-osrm: require-city
	@bash scripts/run_city_osrm.sh $(CITY)

run-all-osrm:
	@bash scripts/run_all_osrm.sh

generate-hex-zones: require-city
	@$(PYTHON) -m app.pipelines.generate_hex_zones --city $(CITY)

build-hex-matrix: require-city
	@$(PYTHON) -m app.pipelines.build_hex_route_matrix --city $(CITY)

check-route-quality: require-city
	@$(PYTHON) -m app.quality.route_quality_check --city $(CITY)

test-hanoi-route:
	@curl -s "http://127.0.0.1:5001/route/v1/driving/105.8342,21.0278;105.8542,21.0178?overview=false"

test-danang-route:
	@curl -s "http://127.0.0.1:5002/route/v1/driving/108.2208,16.0678;108.2450,16.0544?overview=false"

test-hcm-route:
	@curl -s "http://127.0.0.1:5003/route/v1/driving/106.7009,10.7769;106.6891,10.7626?overview=false"

test:
	@pytest

clean-osrm: require-city
	@bash scripts/clean_osrm.sh $(CITY)

