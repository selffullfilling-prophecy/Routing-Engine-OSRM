from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

from app.services.city_service import CityService


def _format_number(value: float | int | None) -> str:
    if pd.isna(value):
        return "n/a"
    if isinstance(value, float):
        return f"{value:.2f}"
    return str(value)


def _markdown_table(df: pd.DataFrame, columns: list[str]) -> str:
    if df.empty:
        return "_No rows._"
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join("---" for _ in columns) + " |",
    ]
    for record in df[columns].to_dict("records"):
        values = [_format_number(record.get(column)) for column in columns]
        lines.append("| " + " | ".join(values) + " |")
    return "\n".join(lines)


def build_quality_report(matrix_path: str | Path) -> str:
    path = Path(matrix_path)
    if not path.exists():
        raise FileNotFoundError(f"Route matrix CSV not found: {path}")

    df = pd.read_csv(path)
    total_rows = len(df)
    status_counts = df["route_status"].value_counts(dropna=False).to_dict()
    null_distance_count = int(df["distance_m"].isna().sum())
    null_duration_count = int(df["duration_s"].isna().sum())
    invalid_distance_count = int(((df["distance_m"].notna()) & (df["distance_m"] < 0)).sum())
    invalid_duration_count = int(((df["duration_s"].notna()) & (df["duration_s"] < 0)).sum())

    success = df[df["route_status"] == "success"].copy()
    speed = success["speed_kmh"].dropna()
    speed_stats = {
        "min": speed.min() if not speed.empty else None,
        "max": speed.max() if not speed.empty else None,
        "mean": speed.mean() if not speed.empty else None,
        "p50": speed.quantile(0.50) if not speed.empty else None,
        "p95": speed.quantile(0.95) if not speed.empty else None,
    }

    failure_count = int((df["route_status"] == "no_route").sum())
    failure_rate = failure_count / total_rows if total_rows else 1.0
    if failure_rate <= 0.05:
        conclusion = "PASS"
    elif failure_rate <= 0.15:
        conclusion = "WARNING"
    else:
        conclusion = "FAIL"

    fast_outliers = success[success["speed_kmh"] > 100]
    slow_outliers = success[success["speed_kmh"] < 1]
    top_duration = success.sort_values("duration_s", ascending=False).head(10)
    top_distance = success.sort_values("distance_m", ascending=False).head(10)

    lines = [
        "# Route Quality Report",
        "",
        f"Total rows: {total_rows}",
        f"Unique source hex: {df['source_hex_id'].nunique()}",
        f"Unique target hex: {df['target_hex_id'].nunique()}",
        "",
        "## Count by route_status",
    ]
    for status, count in status_counts.items():
        lines.append(f"- {status}: {count}")

    lines.extend(
        [
            "",
            "## Null and Invalid Metrics",
            f"- Null distance count: {null_distance_count}",
            f"- Null duration count: {null_duration_count}",
            f"- Negative/invalid distance count: {invalid_distance_count}",
            f"- Negative/invalid duration count: {invalid_duration_count}",
            "",
            "## Speed Stats",
            f"- min: {_format_number(speed_stats['min'])}",
            f"- max: {_format_number(speed_stats['max'])}",
            f"- mean: {_format_number(speed_stats['mean'])}",
            f"- p50: {_format_number(speed_stats['p50'])}",
            f"- p95: {_format_number(speed_stats['p95'])}",
            "",
            "## Outliers",
            f"- speed_kmh > 100: {len(fast_outliers)}",
            f"- speed_kmh < 1 with success: {len(slow_outliers)}",
            "",
            "## Top 10 Longest Duration Routes",
            _markdown_table(
                top_duration,
                ["source_hex_id", "target_hex_id", "duration_s", "distance_m", "speed_kmh"],
            ),
            "",
            "## Top 10 Longest Distance Routes",
            _markdown_table(
                top_distance,
                ["source_hex_id", "target_hex_id", "duration_s", "distance_m", "speed_kmh"],
            ),
            "",
            "## Final Conclusion",
            f"{conclusion}: failure_rate={failure_rate:.2%}",
        ]
    )
    return "\n".join(lines) + "\n"


def write_quality_report(matrix_path: str | Path, report_path: str | Path) -> str:
    report = build_quality_report(matrix_path)
    output_path = Path(report_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(report, encoding="utf-8")
    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Build route matrix quality report.")
    parser.add_argument("--city", required=True, choices=["hanoi", "danang", "hochiminh"])
    args = parser.parse_args()

    city_service = CityService(args.city)
    write_quality_report(city_service.matrix_output_path, city_service.report_output_path)
    print(f"Wrote {city_service.report_output_path}")


if __name__ == "__main__":
    main()
