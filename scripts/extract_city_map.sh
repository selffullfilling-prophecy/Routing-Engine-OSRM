#!/usr/bin/env bash
set -euo pipefail

CITY="${1:-}"
SOURCE_MAP="osrm-data/source/vietnam-latest.osm.pbf"

log() {
  echo "[extract-city-map] $*"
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
    if [[ "$1" == "osmium" ]]; then
      echo "Install with: sudo apt-get update && sudo apt-get install -y osmium-tool" >&2
    fi
    exit 1
  fi
}

validate_city "${CITY}"
require_tool osmium

if [[ ! -f "${SOURCE_MAP}" ]]; then
  echo "Source map not found: ${SOURCE_MAP}. Run make download-source-map first." >&2
  exit 1
fi

POLYGON="service-areas/${CITY}.geojson"
OUTPUT="osrm-data/cities/${CITY}/raw/${CITY}.osm.pbf"
mkdir -p "$(dirname "${OUTPUT}")"

log "Extracting ${CITY} from ${SOURCE_MAP}"
osmium extract -p "${POLYGON}" "${SOURCE_MAP}" -o "${OUTPUT}" --overwrite
log "Wrote ${OUTPUT}"

