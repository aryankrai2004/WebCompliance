from __future__ import annotations

from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_pdf_report(output_path: Path, report_data: dict[str, Any]) -> Path:
    """Generate a comprehensive, audit-ready compliance assessment PDF using ReportLab."""
    output_path.parent.mkdir(parents=True, exist_ok=True)
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=letter,
        leftMargin=0.65 * inch,
        rightMargin=0.65 * inch,
        topMargin=0.65 * inch,
        bottomMargin=0.65 * inch,
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "WcsTitle",
        parent=styles["Heading1"],
        fontSize=18,
        textColor=colors.HexColor("#760009"),
        spaceAfter=6,
    )
    h2_style = ParagraphStyle(
        "WcsH2",
        parent=styles["Heading2"],
        fontSize=12.5,
        textColor=colors.HexColor("#003A5C"),
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = styles["BodyText"]
    body_style.fontSize = 9
    body_style.leading = 12.5

    elements: list[Any] = []
    elements.append(Paragraph("WebCompliance Scanner — Assessment Report", title_style))
    elements.append(Paragraph(f"<b>{report_data.get('title', 'Compliance Report')}</b>", body_style))
    elements.append(Spacer(1, 8))

    applicability = report_data.get("applicability", {})
    coverage = report_data.get("coverage", {})

    meta_rows = [
        ["Report ID", str(report_data.get("report_id", ""))],
        ["Scan ID / Parent Retest", f"{report_data.get('scan_id', '')} (Parent: {report_data.get('parent_scan_id') or 'None'})"],
        ["Target Website", str(report_data.get("target_url", ""))],
        ["Frameworks", str(report_data.get("framework", ""))],
        ["HIPAA / GDPR Applicability", f"HIPAA: {applicability.get('hipaa', 'SELF_SELECTED')} | GDPR: {applicability.get('gdpr', 'SELF_SELECTED')}"],
        ["Scan Date / Duration", f"{report_data.get('scan_date', '')} ({report_data.get('duration_seconds', 0)}s)"],
        ["Generated At", f"{report_data.get('generated_at', '')} by {report_data.get('generated_by', '')}"],
        ["Authorization & Scope", str(report_data.get("scope_summary", ""))],
    ]
    meta_table = Table(meta_rows, colWidths=[1.9 * inch, 5.2 * inch])
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F4F4F2")),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4D5D3")),
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("PADDING", (0, 0), (-1, -1), 4.5),
            ]
        )
    )
    elements.append(meta_table)

    elements.append(Paragraph("Control Coverage & Outcome Breakdown", h2_style))
    cov_rows = [
        ["Applicable Controls", "PASS", "FAIL", "WARNING", "MANUAL_REVIEW", "NOT_TESTED", "N/A", "Auto Coverage"],
        [
            str(coverage.get("applicable_controls", 0)),
            str(coverage.get("passed", 0)),
            str(coverage.get("failed", 0)),
            str(coverage.get("warnings", 0)),
            str(coverage.get("manual_review", 0)),
            str(coverage.get("not_tested", 0)),
            str(coverage.get("not_applicable", 0)),
            f"{coverage.get('automated_coverage_percent', 0.0)}%",
        ],
    ]
    cov_table = Table(cov_rows, colWidths=[1.1 * inch, 0.65 * inch, 0.65 * inch, 0.8 * inch, 1.1 * inch, 0.9 * inch, 0.6 * inch, 1.3 * inch])
    cov_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#006A63")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4D5D3")),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("PADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(cov_table)
    elements.append(Spacer(1, 6))
    elements.append(Paragraph(str(report_data.get("summary_note", "")), body_style))

    elements.append(Paragraph("Methodology, Limitations & Non-Certification Disclaimer", h2_style))
    elements.append(Paragraph(str(report_data.get("disclaimer", "")), body_style))

    findings = report_data.get("findings", [])
    elements.append(Paragraph(f"Findings ({len(findings)})", h2_style))
    if not findings:
        elements.append(Paragraph("No technical findings recorded in this report scope.", body_style))
    else:
        rows = [["ID", "Framework", "Severity", "Status / Retest", "Title, Evidence Hash & Remediation"]]
        for f in findings:
            detail = (
                f"<b>{f.get('title', '')}</b><br/>"
                f"Ref: {f.get('control_reference', '')} | URL: {f.get('affected_url', '')}<br/>"
                f"Evidence SHA-256: {str(f.get('evidence_sha256', ''))[:16]}<br/>"
                f"Remediation: {f.get('remediation', '')}"
            )
            rows.append(
                [
                    str(f.get("id", "")),
                    str(f.get("framework", "")),
                    str(f.get("severity", "")),
                    f"{f.get('assessment_status', '')}\n({f.get('retest_status', 'INITIAL')})",
                    Paragraph(detail, body_style),
                ]
            )
        f_table = Table(rows, colWidths=[0.85 * inch, 0.7 * inch, 0.65 * inch, 1.0 * inch, 3.9 * inch], repeatRows=1)
        f_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#003A5C")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4D5D3")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(f_table)

    manual_items = report_data.get("manual_evidence", [])
    if manual_items:
        elements.append(Paragraph(f"Manual Organizational Evidence & Reviewer Approvals ({len(manual_items)})", h2_style))
        m_rows = [["Evidence ID", "Control ID", "Category", "Review Status", "Approval", "Approved By"]]
        for m in manual_items:
            m_rows.append(
                [
                    str(m.get("id", "")),
                    str(m.get("control_id", "")),
                    str(m.get("category", "")),
                    str(m.get("review_status", "")),
                    str(m.get("approval_status", "")),
                    str(m.get("approved_by", "")) or "-",
                ]
            )
        m_table = Table(m_rows, colWidths=[1.1 * inch, 1.1 * inch, 1.4 * inch, 1.1 * inch, 1.0 * inch, 1.4 * inch])
        m_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#760009")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#D4D5D3")),
                    ("FONTSIZE", (0, 0), (-1, -1), 8),
                    ("PADDING", (0, 0), (-1, -1), 4),
                ]
            )
        )
        elements.append(m_table)

    doc.build(elements)
    return output_path
