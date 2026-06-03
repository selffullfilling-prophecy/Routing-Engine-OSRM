from __future__ import annotations

import pandas as pd

from app.quality.route_quality_check import build_quality_report


def test_quality_report_contains_summary_and_conclusion(tmp_path) -> None:
    matrix_path = tmp_path / "hex_route_matrix.csv"
    pd.DataFrame(
        [
            {
                "source_hex_id": "a",
                "target_hex_id": "a",
                "distance_m": 0,
                "duration_s": 0,
                "speed_kmh": 0,
                "route_status": "same_hex",
                "calculated_at": "2026-06-03T00:00:00+00:00",
            },
            {
                "source_hex_id": "a",
                "target_hex_id": "b",
                "distance_m": 1000,
                "duration_s": 100,
                "speed_kmh": 36,
                "route_status": "success",
                "calculated_at": "2026-06-03T00:00:00+00:00",
            },
        ]
    ).to_csv(matrix_path, index=False)

    report = build_quality_report(matrix_path)

    assert "Total rows: 2" in report
    assert "## Count by route_status" in report
    assert "PASS" in report

