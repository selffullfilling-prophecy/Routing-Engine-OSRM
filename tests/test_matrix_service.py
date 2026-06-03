from __future__ import annotations

import pandas as pd

from app.services.matrix_service import MatrixService


class FakeOSRMClient:
    def table(self, sources, destinations):
        return {
            "status": "success",
            "raw": {
                "code": "Ok",
                "durations": [[0.0, 100.0], [120.0, 0.0]],
                "distances": [[0.0, 1000.0], [1500.0, 0.0]],
            },
        }


def test_build_matrix_outputs_expected_rows_and_statuses() -> None:
    hex_zones = pd.DataFrame(
        [
            {
                "hex_id": "hex_a",
                "center_lat": 21.0,
                "center_lon": 105.8,
                "city": "hanoi",
                "h3_resolution": 8,
            },
            {
                "hex_id": "hex_b",
                "center_lat": 21.1,
                "center_lon": 105.9,
                "city": "hanoi",
                "h3_resolution": 8,
            },
        ]
    )
    service = MatrixService(FakeOSRMClient(), batch_size=2)

    matrix = service.build_matrix(hex_zones)

    assert len(matrix) == 4
    assert set(matrix[matrix["source_hex_id"] == matrix["target_hex_id"]]["route_status"]) == {"same_hex"}
    route = matrix[(matrix["source_hex_id"] == "hex_a") & (matrix["target_hex_id"] == "hex_b")].iloc[0]
    assert route["route_status"] == "success"
    assert route["speed_kmh"] == 36.0

