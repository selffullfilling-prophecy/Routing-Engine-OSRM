from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd

from app.clients.osrm_client import OSRMClient
from app.schemas.hex_schema import HexZone

REQUIRED_HEX_COLUMNS = {"hex_id", "center_lat", "center_lon", "city", "h3_resolution"}
MATRIX_COLUMNS = [
    "source_hex_id",
    "target_hex_id",
    "distance_m",
    "duration_s",
    "speed_kmh",
    "route_status",
    "calculated_at",
]


def chunk_records(records: list[dict[str, Any]], batch_size: int) -> list[list[dict[str, Any]]]:
    if batch_size <= 0:
        raise ValueError("batch_size must be positive")
    return [records[index : index + batch_size] for index in range(0, len(records), batch_size)]


class MatrixService:
    def __init__(self, osrm_client: OSRMClient, batch_size: int = 50) -> None:
        self.osrm_client = osrm_client
        self.batch_size = batch_size

    @staticmethod
    def load_hex_zones(path: str | Path, limit_hex: int | None = None) -> pd.DataFrame:
        csv_path = Path(path)
        if not csv_path.exists():
            raise FileNotFoundError(f"Hex zones CSV not found: {csv_path}")
        df = pd.read_csv(csv_path)
        missing = REQUIRED_HEX_COLUMNS - set(df.columns)
        if missing:
            raise ValueError(f"Hex zones CSV is missing columns: {', '.join(sorted(missing))}")
        records = []
        for record in df.to_dict("records"):
            zone = HexZone(**record)
            if hasattr(zone, "model_dump"):
                records.append(zone.model_dump())
            else:
                records.append(zone.dict())
        validated = pd.DataFrame(records)
        if limit_hex is not None:
            validated = validated.head(limit_hex)
        return validated

    def build_matrix(self, hex_zones: pd.DataFrame) -> pd.DataFrame:
        records = [
            {
                "id": row.hex_id,
                "lat": float(row.center_lat),
                "lon": float(row.center_lon),
            }
            for row in hex_zones.itertuples(index=False)
        ]
        calculated_at = datetime.now(timezone.utc).isoformat()
        rows: list[dict[str, Any]] = []

        for source_batch in chunk_records(records, self.batch_size):
            for destination_batch in chunk_records(records, self.batch_size):
                response = self.osrm_client.table(source_batch, destination_batch)
                if response.get("status") == "success":
                    payload = response["raw"]
                    durations = payload.get("durations", [])
                    distances = payload.get("distances", [])
                else:
                    durations = []
                    distances = []

                for source_index, source in enumerate(source_batch):
                    for destination_index, destination in enumerate(destination_batch):
                        rows.append(
                            self._build_row(
                                source=source,
                                destination=destination,
                                durations=durations,
                                distances=distances,
                                source_index=source_index,
                                destination_index=destination_index,
                                calculated_at=calculated_at,
                                request_failed=response.get("status") != "success",
                            )
                        )

        return pd.DataFrame(rows, columns=MATRIX_COLUMNS)

    @staticmethod
    def _build_row(
        source: dict[str, Any],
        destination: dict[str, Any],
        durations: list[list[float | None]],
        distances: list[list[float | None]],
        source_index: int,
        destination_index: int,
        calculated_at: str,
        request_failed: bool,
    ) -> dict[str, Any]:
        if source["id"] == destination["id"]:
            return {
                "source_hex_id": source["id"],
                "target_hex_id": destination["id"],
                "distance_m": 0,
                "duration_s": 0,
                "speed_kmh": 0,
                "route_status": "same_hex",
                "calculated_at": calculated_at,
            }

        duration = None
        distance = None
        if not request_failed:
            try:
                duration = durations[source_index][destination_index]
                distance = distances[source_index][destination_index]
            except (IndexError, TypeError):
                duration = None
                distance = None

        if duration is None or distance is None:
            return {
                "source_hex_id": source["id"],
                "target_hex_id": destination["id"],
                "distance_m": None,
                "duration_s": None,
                "speed_kmh": None,
                "route_status": "no_route",
                "calculated_at": calculated_at,
            }

        speed = distance / duration * 3.6 if duration > 0 else None
        return {
            "source_hex_id": source["id"],
            "target_hex_id": destination["id"],
            "distance_m": distance,
            "duration_s": duration,
            "speed_kmh": speed,
            "route_status": "success",
            "calculated_at": calculated_at,
        }
