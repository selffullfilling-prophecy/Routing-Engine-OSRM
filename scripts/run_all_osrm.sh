#!/usr/bin/env bash
set -euo pipefail

log() {
  echo "[run-all-osrm] $*"
}

if ! command -v docker >/dev/null 2>&1; then
  echo "Missing required tool: docker" >&2
  exit 1
fi

if ! docker info >/dev/null 2>&1; then
  echo "Docker is not running or not reachable. Start Docker and retry." >&2
  exit 1
fi

log "Starting all OSRM services in detached mode"
docker compose up -d

