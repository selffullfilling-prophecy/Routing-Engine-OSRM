#!/usr/bin/env bash
set -euo pipefail

CITY="${1:-}"
OSRM_IMAGE="${OSRM_IMAGE:-ghcr.io/project-osrm/osrm-backend}"

log() {
  echo "[run-city-osrm] $*"
}

validate_city() {
  case "$1" in
    hanoi) PORT=5001 ;;
    danang) PORT=5002 ;;
    hochiminh) PORT=5003 ;;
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

BUILD_DIR="osrm-data/cities/${CITY}/build"
OSRM_BASE="${BUILD_DIR}/${CITY}.osrm"
CONTAINER_NAME="osrm-${CITY}"

if [[ ! -f "${OSRM_BASE}" ]]; then
  echo "OSRM build not found: ${OSRM_BASE}. Run make build-city-osrm CITY=${CITY} first." >&2
  exit 1
fi

if docker ps -a --format '{{.Names}}' | grep -qx "${CONTAINER_NAME}"; then
  log "Removing existing container ${CONTAINER_NAME}"
  docker rm -f "${CONTAINER_NAME}" >/dev/null
fi

log "Starting ${CONTAINER_NAME} on port ${PORT}"
docker run --rm --name "${CONTAINER_NAME}" -p "${PORT}:5000" -v "$(pwd)/${BUILD_DIR}:/data" "${OSRM_IMAGE}" osrm-routed --algorithm mld "/data/${CITY}.osrm"
