import json
import os
import shutil
from datetime import datetime, timedelta, timezone
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from models import Document, LandRecord, SystemSetting, User, VerificationHistory, db
from ocr.parser import parse_land_area
from services.auth_utils import hash_password
from validation.validator import validate_land_record


DEFAULT_SETTINGS = [
    ("ocr_engine", "auto", "Preferred OCR engine: 'auto' (EasyOCR + PyMuPDF), 'easyocr', or 'tesseract'"),
    ("max_upload_mb", "16", "Maximum allowed document file size in megabytes"),
    ("auto_validate_on_save", "true", "Automatically run rule-based validation whenever a record is created or updated"),
    ("min_confidence_threshold", "70", "Minimum OCR confidence percentage before flagging for manual review"),
]


def _create_sample_pdf(filepath: str, title: str, fields: dict):
    c = canvas.Canvas(filepath, pagesize=A4)
    width, height = A4

    # Header border
    c.setStrokeColor(colors.HexColor("#0F2A4A"))
    c.setLineWidth(2)
    c.rect(36, 36, width - 72, height - 72)

    c.setFillColor(colors.HexColor("#0F2A4A"))
    c.rect(36, height - 106, width - 72, 70, fill=1, stroke=0)

    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 15)
    c.drawString(52, height - 66, "DEPARTMENT OF LAND RECORDS & REVENUE")
    c.setFont("Helvetica", 10)
    c.drawString(52, height - 86, title)

    y = height - 145
    c.setFillColor(colors.black)
    rows = [
        ("Owner Name", fields.get("owner_name", "Not Detected")),
        ("Father's/Husband's Name", fields.get("father_husband_name", "Not Detected")),
        ("Khasra Number", fields.get("khasra_number", "Not Detected")),
        ("Khata Number", fields.get("khata_number", "Not Detected")),
        ("Plot Number", fields.get("plot_number", "Not Detected")),
        ("Village Name", fields.get("village_name", "Not Detected")),
        ("Tehsil", fields.get("tehsil", "Not Detected")),
        ("District", fields.get("district", "Not Detected")),
        ("State", fields.get("state", "Not Detected")),
        ("Land Area", fields.get("land_area", "Not Detected")),
        ("Land Type", fields.get("land_type", "Not Detected")),
        ("Survey Number", fields.get("survey_number", "Not Detected")),
        ("Document Registration Number", fields.get("document_registration_number", "Not Detected")),
    ]
    for label, value in rows:
        if value == "Not Detected":
            continue
        c.setFont("Helvetica-Bold", 11)
        c.drawString(58, y, f"{label}:")
        c.setFont("Helvetica", 11)
        c.drawString(265, y, str(value))
        c.setStrokeColor(colors.HexColor("#E2E8F0"))
        c.setLineWidth(0.5)
        c.line(58, y - 8, width - 58, y - 8)
        y -= 32

    c.setFont("Helvetica-Oblique", 9)
    c.setFillColor(colors.HexColor("#475569"))
    c.drawString(58, 70, "Certified Extract of Record of Rights (Khatauni / Jamabandi) — Generated for Digital Verification")
    c.save()


def _create_sample_scan_png(filepath: str, title: str, fields: dict):
    img = Image.new("RGB", (1240, 1650), color=(248, 246, 240))
    draw = ImageDraw.Draw(img)

    try:
        font_title = ImageFont.truetype("arialbd.ttf", 34)
        font_sub = ImageFont.truetype("arial.ttf", 22)
        font_bold = ImageFont.truetype("arialbd.ttf", 24)
        font_reg = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font_title = ImageFont.load_default()
        font_sub = font_title
        font_bold = font_title
        font_reg = font_title

    # Outer border
    draw.rectangle([(40, 40), (1200, 1610)], outline=(15, 42, 74), width=4)
    draw.rectangle([(40, 40), (1200, 165)], fill=(15, 42, 74))
    draw.text((70, 65), "REVENUE & LAND RECORD EXTRACT", fill=(255, 255, 255), font=font_title)
    draw.text((70, 115), title, fill=(219, 234, 254), font=font_sub)

    y = 220
    rows = [
        ("Owner Name", fields.get("owner_name")),
        ("Father/Husband Name", fields.get("father_husband_name")),
        ("Khasra Number", fields.get("khasra_number")),
        ("Khata Number", fields.get("khata_number")),
        ("Plot Number", fields.get("plot_number")),
        ("Village Name", fields.get("village_name")),
        ("Tehsil", fields.get("tehsil")),
        ("District", fields.get("district")),
        ("State", fields.get("state")),
        ("Land Area", fields.get("land_area")),
        ("Land Type", fields.get("land_type")),
        ("Survey Number", fields.get("survey_number")),
        ("Document Registration Number", fields.get("document_registration_number")),
    ]
    for label, value in rows:
        if not value or value == "Not Detected":
            continue
        draw.text((75, y), f"{label}: {value}", fill=(15, 23, 42), font=font_reg)
        draw.line([(75, y + 42), (1165, y + 42)], fill=(203, 213, 225), width=2)
        y += 82

    draw.text(
        (75, 1540),
        "Official Scanned Copy - District Revenue Office Archive",
        fill=(71, 85, 105),
        font=font_sub,
    )
    img.save(filepath, format="PNG")


def _format_raw_text(fields: dict) -> str:
    label_map = [
        ("Owner Name", "owner_name"),
        ("Father's/Husband's Name", "father_husband_name"),
        ("Khasra Number", "khasra_number"),
        ("Khata Number", "khata_number"),
        ("Plot Number", "plot_number"),
        ("Village Name", "village_name"),
        ("Tehsil", "tehsil"),
        ("District", "district"),
        ("State", "state"),
        ("Land Area", "land_area"),
        ("Land Type", "land_type"),
        ("Survey Number", "survey_number"),
        ("Document Registration Number", "document_registration_number"),
    ]
    lines = ["DEPARTMENT OF LAND RECORDS & REVENUE"]
    for label, key in label_map:
        val = fields.get(key)
        if val and val != "Not Detected":
            lines.append(f"{label}: {val}")
    return "\n".join(lines)


def ensure_sample_files(sample_dir: str):
    """Generates standalone sample documents in sample_documents/ for user testing."""
    os.makedirs(sample_dir, exist_ok=True)
    specs = [
        (
            "sample_valid_land_record.pdf",
            "pdf",
            "Official Khatauni Record — Valid Parcel",
            {
                "owner_name": "Ananya Deshmukh",
                "father_husband_name": "Prakash Deshmukh",
                "khasra_number": "512/3",
                "khata_number": "KH-891",
                "plot_number": "P-44",
                "village_name": "Kheda",
                "tehsil": "Haveli",
                "district": "Pune",
                "state": "Maharashtra",
                "land_area": "1.65 Hectares",
                "land_type": "Agricultural",
                "survey_number": "SY-512/3",
                "document_registration_number": "REG-MH-2025-3318",
            },
        ),
        (
            "sample_scanned_land_record.png",
            "png",
            "Scanned Jamabandi Extract — Image Test",
            {
                "owner_name": "Rameshwar Prasad Tiwari",
                "father_husband_name": "Bhola Nath Tiwari",
                "khasra_number": "640/1",
                "khata_number": "KT-204",
                "plot_number": "PL-19",
                "village_name": "Bilha",
                "tehsil": "Bilha",
                "district": "Bilaspur",
                "state": "Chhattisgarh",
                "land_area": "3.20 Acres",
                "land_type": "Irrigated",
                "survey_number": "SV-640",
                "document_registration_number": "REG-CG-2025-7724",
            },
        ),
        (
            "sample_incomplete_land_record.png",
            "png",
            "Scanned Land Extract — Missing Fields Test",
            {
                "owner_name": "Meenakshi Sundaram",
                "father_husband_name": "Not Detected",
                "khasra_number": "901/2",
                "khata_number": "Not Detected",
                "plot_number": "Not Detected",
                "village_name": "Adyar",
                "tehsil": "Guindy",
                "district": "Chennai",
                "state": "Tamil Nadu",
                "land_area": "2400 Sq.Ft",
                "land_type": "Residential",
                "survey_number": "SV-901",
                "document_registration_number": "REG-TN-2025-1190",
            },
        ),
    ]
    for fname, ftype, title, fields in specs:
        out_path = os.path.join(sample_dir, fname)
        if not os.path.exists(out_path):
            if ftype == "pdf":
                _create_sample_pdf(out_path, title, fields)
            else:
                _create_sample_scan_png(out_path, title, fields)


def seed_database(upload_folder: str, preview_folder: str, sample_dir: str):
    # Settings
    for key, val, desc in DEFAULT_SETTINGS:
        if not SystemSetting.query.filter_by(key=key).first():
            db.session.add(SystemSetting(key=key, value=val, description=desc))

    # Default users
    admin = User.query.filter_by(username="admin").first()
    if not admin:
        admin = User(
            full_name="Dr. Arvind Kulkarni",
            username="admin",
            email="admin@landrecords.gov.in",
            password_hash=hash_password("Admin@123"),
            role="admin",
            department="State Revenue Administration",
            is_active=True,
        )
        db.session.add(admin)

    operator = User.query.filter_by(username="operator").first()
    if not operator:
        operator = User(
            full_name="Priya Nair",
            username="operator",
            email="operator@landrecords.gov.in",
            password_hash=hash_password("Operator@123"),
            role="operator",
            department="District Digitization Cell",
            is_active=True,
        )
        db.session.add(operator)

    db.session.commit()

    ensure_sample_files(sample_dir)

    # Only seed demonstration records if database currently has zero land records
    if LandRecord.query.count() > 0:
        return

    now = datetime.now(timezone.utc)
    demo_specs = [
        {
            "filename": "demo_rampur_142_2.pdf",
            "file_type": "pdf",
            "title": "Sample Land Record — Rampur Khasra 142/2",
            "created_offset_days": 65,
            "verification_status": "approved",
            "remarks": "Verified against original village Khatauni register.",
            "fields": {
                "owner_name": "Rajesh Kumar Sharma",
                "father_husband_name": "Mohan Lal Sharma",
                "khasra_number": "142/2",
                "khata_number": "KH-104",
                "plot_number": "PL-12",
                "village_name": "Rampur",
                "tehsil": "Sadar",
                "district": "Lucknow",
                "state": "Uttar Pradesh",
                "land_area": "2.45 Hectares",
                "land_type": "Agricultural",
                "survey_number": "SV-142/2",
                "document_registration_number": "REG-UP-2024-8841",
            },
        },
        {
            "filename": "demo_shivpur_218_1.png",
            "file_type": "png",
            "title": "Sample Land Record — Shivpur Khasra 218/1",
            "created_offset_days": 40,
            "verification_status": "approved",
            "remarks": "All 13 fields verified cleanly.",
            "fields": {
                "owner_name": "Sunita Devi Verma",
                "father_husband_name": "Ramesh Verma",
                "khasra_number": "218/1",
                "khata_number": "KH-229",
                "plot_number": "PL-08",
                "village_name": "Shivpur",
                "tehsil": "Mohanlalganj",
                "district": "Lucknow",
                "state": "Uttar Pradesh",
                "land_area": "1.80 Acres",
                "land_type": "Residential",
                "survey_number": "SV-218/1",
                "document_registration_number": "REG-UP-2024-9102",
            },
        },
        {
            "filename": "demo_kurali_77_4.png",
            "file_type": "png",
            "title": "Sample Land Record — Kurali Khasra 77/4",
            "created_offset_days": 18,
            "verification_status": "pending",
            "remarks": "Awaiting manual verification for missing supplementary fields.",
            "fields": {
                "owner_name": "Harpreet Singh Gill",
                "father_husband_name": "Not Detected",
                "khasra_number": "77/4",
                "khata_number": "KH-051",
                "plot_number": "Not Detected",
                "village_name": "Kurali",
                "tehsil": "Kharar",
                "district": "Mohali",
                "state": "Punjab",
                "land_area": "3.10 Acres",
                "land_type": "Agricultural",
                "survey_number": "SV-77",
                "document_registration_number": "REG-PB-2025-3304",
            },
        },
        {
            "filename": "demo_rampur_duplicate_142_2.pdf",
            "file_type": "pdf",
            "title": "Sample Land Record — Duplicate & Area Error",
            "created_offset_days": 8,
            "verification_status": "pending",
            "remarks": "Flagged automatically by rule engine for duplicate Khasra and invalid area.",
            "fields": {
                "owner_name": "Mahesh Chandra Patel",
                "father_husband_name": "Suresh Patel",
                "khasra_number": "142/2",
                "khata_number": "KH-410",
                "plot_number": "PL-99",
                "village_name": "Rampur",
                "tehsil": "Sadar",
                "district": "Lucknow",
                "state": "Uttar Pradesh",
                "land_area": "-1.50 Hectares",
                "land_type": "Commercial",
                "survey_number": "SV-410",
                "document_registration_number": "REG-UP-2025-9550",
            },
        },
        {
            "filename": "demo_bassi_309_a.png",
            "file_type": "png",
            "title": "Sample Land Record — Rejected Incomplete Scan",
            "created_offset_days": 3,
            "verification_status": "rejected",
            "remarks": "Rejected: Land Area illegible and Khasra format failed verification.",
            "fields": {
                "owner_name": "Vikramjit Singh Rathore",
                "father_husband_name": "Bhawani Singh",
                "khasra_number": "309/A",
                "khata_number": "KH-712",
                "plot_number": "PL-31",
                "village_name": "Bassi",
                "tehsil": "Bassi",
                "district": "Jaipur",
                "state": "Rajasthan",
                "land_area": "Not Detected",
                "land_type": "Barren",
                "survey_number": "SV-309",
                "document_registration_number": "REG-RJ-2025-4410",
            },
        },
    ]

    for idx, spec in enumerate(demo_specs, start=1):
        stored_name = f"seed_{idx}_{spec['filename']}"
        file_path = os.path.join(upload_folder, stored_name)
        preview_name = f"seed_{idx}_preview.png"
        preview_path = os.path.join(preview_folder, preview_name)

        if spec["file_type"] == "pdf":
            _create_sample_pdf(file_path, spec["title"], spec["fields"])
            import pymupdf as fitz

            pdf_doc = fitz.open(file_path)
            pix = pdf_doc[0].get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
            pix.save(preview_path)
            pdf_doc.close()
        else:
            _create_sample_scan_png(file_path, spec["title"], spec["fields"])
            shutil.copyfile(file_path, preview_path)

        created_dt = now - timedelta(days=spec["created_offset_days"])
        raw_text = _format_raw_text(spec["fields"])
        doc = Document(
            original_filename=spec["filename"],
            stored_filename=stored_name,
            file_path=file_path,
            preview_path=preview_path,
            file_type=spec["file_type"],
            file_size=os.path.getsize(file_path),
            uploaded_by_id=operator.id,
            processing_status="processed",
            ocr_engine_used="PyMuPDF (Digital PDF Text)" if spec["file_type"] == "pdf" else "EasyOCR + OpenCV",
            ocr_confidence=97.5 if spec["file_type"] == "pdf" else 91.4,
            raw_ocr_text=raw_text,
            extracted_json=json.dumps(spec["fields"]),
            preprocessing_info=json.dumps({"mode": "sample_demo_document"}),
            created_at=created_dt,
            processed_at=created_dt,
        )
        db.session.add(doc)
        db.session.flush()

        existing_records = LandRecord.query.all()
        val_result = validate_land_record(
            spec["fields"],
            existing_records=existing_records,
            ocr_snapshot=spec["fields"],
            raw_ocr_text=raw_text,
        )
        area_num, area_unit = parse_land_area(spec["fields"]["land_area"])

        rec = LandRecord(
            document_id=doc.id,
            created_by_id=operator.id,
            verified_by_id=admin.id if spec["verification_status"] in {"approved", "rejected"} else None,
            owner_name=spec["fields"]["owner_name"],
            father_husband_name=spec["fields"]["father_husband_name"],
            khasra_number=spec["fields"]["khasra_number"],
            khata_number=spec["fields"]["khata_number"],
            plot_number=spec["fields"]["plot_number"],
            village_name=spec["fields"]["village_name"],
            tehsil=spec["fields"]["tehsil"],
            district=spec["fields"]["district"],
            state=spec["fields"]["state"],
            land_area=spec["fields"]["land_area"],
            land_area_numeric=area_num,
            land_area_unit=area_unit,
            land_type=spec["fields"]["land_type"],
            survey_number=spec["fields"]["survey_number"],
            document_registration_number=spec["fields"]["document_registration_number"],
            original_ocr_snapshot=json.dumps(spec["fields"]),
            field_verification_status=json.dumps({}),
            validation_status=val_result["validation_status"],
            validation_score=val_result["validation_score"],
            validation_issues=json.dumps(val_result["issues"]),
            verification_status=spec["verification_status"],
            remarks=spec["remarks"],
            is_sample=True,
            created_at=created_dt,
            updated_at=created_dt,
            verified_at=created_dt if spec["verification_status"] in {"approved", "rejected"} else None,
        )
        db.session.add(rec)
        db.session.flush()

        db.session.add(
            VerificationHistory(
                land_record_id=rec.id,
                user_id=operator.id,
                action="ocr_extracted",
                new_values=json.dumps(spec["fields"]),
                remarks="Sample demonstration document processed via OCR.",
                created_at=created_dt,
            )
        )
        if spec["verification_status"] in {"approved", "rejected"}:
            db.session.add(
                VerificationHistory(
                    land_record_id=rec.id,
                    user_id=admin.id,
                    action=spec["verification_status"],
                    remarks=spec["remarks"],
                    created_at=created_dt + timedelta(hours=2),
                )
            )

    db.session.commit()
