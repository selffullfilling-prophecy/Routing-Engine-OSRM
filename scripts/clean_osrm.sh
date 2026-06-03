#!/usr/bin/env bash
set -euo pipefail

TARGET="${1:-}"

log() {
  echo "[clean-osrm] $*"
}

clean_city() {
  local city="$1"
  local build_dir="osrm-data/cities/${city}/build"
  local raw_map="osrm-data/cities/${city}/raw/${city}.osm.pbf"

  mkdir -p "${build_dir}"
  log "Cleaning build files for ${city}"
  find "${build_dir}" -type f ! -name ".gitkeep" -delete

  if [[ "${CLEAN_RAW:-0}" == "1" ]]; then
    log "Removing raw city map for ${city}"
    rm -f "${raw_map}"
  fi
}

case "${TARGET}" in
  hanoi|danang|hochiminh) clean_city "${TARGET}" ;;
  all)
    clean_city hanoi
    clean_city danang
    clean_city hochiminh
    ;;
  *) echo "Invalid clean target: '${TARGET}'. Expected city or all." >&2; exit 1 ;;
esac

