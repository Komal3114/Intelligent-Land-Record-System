import csv
import io
from datetime import datetime
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def generate_records_csv(records: list) -> str:
    output = io.StringIO()
    writer = csv.writer(output)
    headers = [
        "Record ID",
        "Owner Name",
        "Father/Husband Name",
        "Khasra Number",
        "Khata Number",
        "Plot Number",
        "Village Name",
        "Tehsil",
        "District",
        "State",
        "Land Area",
        "Land Type",
        "Survey Number",
        "Document Registration Number",
        "Validation Status",
        "Validation Score",
        "Verification Status",
        "Verified By",
        "Remarks",
        "Created At",
    ]
    writer.writerow(headers)
    for r in records:
        writer.writerow(
            [
                r.id,
                r.owner_name,
                r.father_husband_name,
                r.khasra_number,
                r.khata_number,
                r.plot_number,
                r.village_name,
                r.tehsil,
                r.district,
                r.state,
                r.land_area,
                r.land_type,
                r.survey_number,
                r.document_registration_number,
                r.validation_status,
                r.validation_score,
                r.verification_status,
                r.verified_by.full_name if r.verified_by else "",
                r.remarks or "",
                r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else "",
            ]
        )
    return output.getvalue()


def generate_records_pdf(records: list, summary: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=24,
        leftMargin=24,
        topMargin=28,
        bottomMargin=28,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0F2A4A")
    slate = colors.HexColor("#475569")
    light_bg = colors.HexColor("#F1F5F9")

    title_style = ParagraphStyle(
        "GovTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=navy,
        spaceAfter=4,
    )
    sub_style = ParagraphStyle(
        "GovSub",
        parent=styles["Normal"],
        fontSize=9,
        textColor=slate,
        spaceAfter=12,
    )
    cell_style = ParagraphStyle(
        "Cell",
        parent=styles["Normal"],
        fontSize=7.5,
        leading=9.5,
    )

    elements = []
    elements.append(Paragraph("INTELLIGENT LAND RECORD DIGITALIZATION AND VALIDATION SYSTEM", title_style))
    elements.append(
        Paragraph(
            f"Official Digital Land Registry & Validation Report &nbsp;|&nbsp; Generated: {datetime.now().strftime('%d %b %Y, %I:%M %p')}",
            sub_style,
        )
    )

    # Summary KPI table
    kpi_data = [
        [
            "Total Documents",
            "Total Records",
            "Valid (Green)",
            "Needs Review (Orange)",
            "Errors (Red)",
            "Approved",
            "Success Rate",
        ],
        [
            str(summary.get("total_documents", 0)),
            str(summary.get("total_records", 0)),
            str(summary.get("valid_records", 0)),
            str(summary.get("needs_review_records", 0)),
            str(summary.get("error_records", 0)),
            str(summary.get("approved_records", 0)),
            f"{summary.get('validation_success_rate', 0)}%",
        ],
    ]
    kpi_table = Table(kpi_data, colWidths=[1.4 * inch] * 7)
    kpi_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8.5),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("BACKGROUND", (0, 1), (-1, 1), light_bg),
                ("FONTNAME", (0, 1), (-1, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 1), (-1, 1), 10),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.append(kpi_table)
    elements.append(Spacer(1, 14))

    # Detailed records table
    table_data = [
        [
            "ID",
            "Owner Name",
            "Khasra No.",
            "Khata / Plot",
            "Village / Tehsil",
            "District / State",
            "Area & Type",
            "Reg. No.",
            "Validation",
            "Verification",
        ]
    ]
    for r in records:
        table_data.append(
            [
                str(r.id),
                Paragraph(f"<b>{r.owner_name}</b><br/><font color='#475569'>C/O: {r.father_husband_name}</font>", cell_style),
                Paragraph(r.khasra_number, cell_style),
                Paragraph(f"K: {r.khata_number}<br/>P: {r.plot_number}", cell_style),
                Paragraph(f"{r.village_name}<br/><font color='#475569'>{r.tehsil}</font>", cell_style),
                Paragraph(f"{r.district}<br/><font color='#475569'>{r.state}</font>", cell_style),
                Paragraph(f"{r.land_area}<br/><font color='#475569'>{r.land_type}</font>", cell_style),
                Paragraph(r.document_registration_number, cell_style),
                Paragraph(f"{r.validation_status.upper()}<br/>({r.validation_score}%)", cell_style),
                Paragraph(r.verification_status.upper(), cell_style),
            ]
        )

    col_widths = [
        0.35 * inch,
        1.45 * inch,
        0.75 * inch,
        0.85 * inch,
        1.15 * inch,
        1.1 * inch,
        1.05 * inch,
        1.1 * inch,
        0.95 * inch,
        0.85 * inch,
    ]
    rec_table = Table(table_data, colWidths=col_widths, repeatRows=1)
    rec_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), navy),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]
        )
    )
    elements.append(rec_table)
    doc.build(elements)
    buffer.seek(0)
    return buffer.read()
