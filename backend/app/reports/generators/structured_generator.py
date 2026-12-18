from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any


def generate_json_report(output_path: Path, report_data: dict[str, Any]) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(json.dumps(report_data, indent=2, default=str), encoding="utf-8")
    return output_path


def generate_csv_report(output_path: Path, report_data: dict[str, Any]) -> Path:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    headers = [
        "Finding ID",
        "Scan ID",
        "Framework",
        "Severity",
        "Check Status",
        "Review Status",
        "Control Reference",
        "Title",
        "Affected URL",
        "Remediation",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        for f in report_data.get("findings", []):
            writer.writerow(
                [
                    f.get("id", ""),
                    report_data.get("scan_id", ""),
                    f.get("framework", ""),
                    f.get("severity", ""),
                    f.get("assessment_status", ""),
                    f.get("lifecycle_status", ""),
                    f.get("control_reference", ""),
                    f.get("title", ""),
                    f.get("affected_url", ""),
                    f.get("remediation", ""),
                ]
            )
    return output_path
