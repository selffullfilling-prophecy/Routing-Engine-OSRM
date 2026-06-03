#!/usr/bin/env bash
set -euo pipefail

CITY="${1:-}"
OSRM_IMAGE="${OSRM_IMAGE:-ghcr.io/project-osrm/osrm-backend}"

log() {
  echo "[build-city-osrm] $*"
}

validate_city() {
  case "$1" in
    hanoi|danang|hochiminh) ;;
    *) echo "Invalid city: '$1'. Expected one of: hanoi, danang, hochiminh." >&2; exit 1 ;;
  esac
}

require_tool() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required tool: $1" >&2
    exit 1
  fi
}

validate_city "${CITY}"
require_tool docker

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running or not reachable. Start Docker and retry." >&2
  exit 1
fi

RAW_MAP="osrm-data/cities/${CITY}/raw/${CITY}.osm.pbf"
BUILD_DIR="osrm-data/cities/${CITY}/build"

if [[ ! -f "${RAW_MAP}" ]]; then
  echo "Raw city map not found: ${RAW_MAP}. Run make extract-city-map CITY=${CITY} first." >&2
  exit 1
fi

mkdir -p "${BUILD_DIR}"
cp "${RAW_MAP}" "${BUILD_DIR}/${CITY}.osm.pbf"

log "Running osrm-extract for ${CITY}"
docker run --rm -v "$(pwd)/${BUILD_DIR}:/data" "${OSRM_IMAGE}" osrm-extract -p /opt/car.lua "/data/${CITY}.osm.pbf"

log "Running osrm-partition for ${CITY}"
docker run --rm -v "$(pwd)/${BUILD_DIR}:/data" "${OSRM_IMAGE}" osrm-partition "/data/${CITY}.osrm"

log "Running osrm-customize for ${CITY}"
docker run --rm -v "$(pwd)/${BUILD_DIR}:/data" "${OSRM_IMAGE}" osrm-customize "/data/${CITY}.osrm"

log "OSRM build completed in ${BUILD_DIR}"

