#!/usr/bin/env bash
set -euo pipefail

SOURCE_DIR="osrm-data/source"
PBF_PATH="${SOURCE_DIR}/vietnam-latest.osm.pbf"
MD5_PATH="${PBF_PATH}.md5"
PBF_URL="https://download.geofabrik.de/asia/vietnam-latest.osm.pbf"
MD5_URL="https://download.geofabrik.de/asia/vietnam-latest.osm.pbf.md5"

log() {
  echo "[download-source-map] $*"
}

require_tool() {
  if ! command -v "$1" >/dev/null 2>&1; then
    echo "Missing required tool: $1" >&2
    exit 1
  fi
}

require_tool curl
mkdir -p "${SOURCE_DIR}"

if [[ -f "${PBF_PATH}" && "${FORCE:-0}" != "1" ]]; then
  log "Source map already exists: ${PBF_PATH}. Set FORCE=1 to re-download."
else
  log "Downloading Vietnam OSM PBF from ${PBF_URL}"
  curl -L "${PBF_URL}" -o "${PBF_PATH}"
fi

log "Downloading checksum from ${MD5_URL}"
if ! curl -L "${MD5_URL}" -o "${MD5_PATH}"; then
  log "Checksum download failed; continuing without checksum."
  rm -f "${MD5_PATH}"
fi

if command -v du >/dev/null 2>&1; then
  log "Downloaded file size: $(du -h "${PBF_PATH}" | awk '{print $1}')"
else
  log "Downloaded file: ${PBF_PATH}"
fi

