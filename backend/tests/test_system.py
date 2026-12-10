import io
import json
import os
import sys
import tempfile

import pytest

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from app import create_app
from models import Document, LandRecord, User, db
from services.auth_utils import hash_password
from services.seed_service import _create_sample_pdf, _create_sample_scan_png


@pytest.fixture
def client():
    tmp_dir = tempfile.mkdtemp(prefix="dlrvs_test_")
    upload_dir = os.path.join(tmp_dir, "uploads")
    preview_dir = os.path.join(upload_dir, "previews")
    os.makedirs(preview_dir, exist_ok=True)
    db_path = os.path.join(tmp_dir, "test.db")

    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{db_path}",
            "UPLOAD_FOLDER": upload_dir,
            "PREVIEW_FOLDER": preview_dir,
        }
    )

    with app.app_context():
        admin = User(
            full_name="Test Admin",
            username="testadmin",
            email="admin@test.gov",
            password_hash=hash_password("Admin@123"),
            role="admin",
            is_active=True,
        )
        operator = User(
            full_name="Test Operator",
            username="testop",
            email="op@test.gov",
            password_hash=hash_password("Op@123"),
            role="operator",
            is_active=True,
        )
        db.session.add_all([admin, operator])
        db.session.commit()

    with app.test_client() as test_client:
        test_client.tmp_dir = tmp_dir
        yield test_client


def _auth_header(client, username, password):
    res = client.post("/api/auth/login", json={"identifier": username, "password": password})
    assert res.status_code == 200
    token = res.get_json()["token"]
    return {"Authorization": f"Bearer {token}"}


def test_end_to_end_scenarios(client):
    admin_hdrs = _auth_header(client, "testadmin", "Admin@123")
    op_hdrs = _auth_header(client, "testop", "Op@123")

    # 1. Upload a valid land-record PDF & extract owner/land info
    pdf_path = os.path.join(client.tmp_dir, "valid_record.pdf")
    _create_sample_pdf(
        pdf_path,
        "Test Land Record PDF",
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
    )
    with open(pdf_path, "rb") as f:
        up_res = client.post(
            "/api/documents/upload",
            data={"file": (io.BytesIO(f.read()), "valid_record.pdf")},
            headers=op_hdrs,
            content_type="multipart/form-data",
        )
    assert up_res.status_code == 201
    pdf_doc_id = up_res.get_json()["document"]["id"]

    ocr_res = client.post(f"/api/documents/{pdf_doc_id}/process-ocr", headers=op_hdrs)
    assert ocr_res.status_code == 200
    extracted = ocr_res.get_json()["document"]["extracted_fields"]
    assert extracted["owner_name"] == "Ananya Deshmukh"
    assert extracted["khasra_number"] == "512/3"
    assert extracted["district"] == "Pune"
    assert extracted["land_area"] == "1.65 Hectares"

    # Save valid record
    rec_res = client.post(
        "/api/records",
        json={"document_id": pdf_doc_id, **extracted},
        headers=op_hdrs,
    )
    assert rec_res.status_code == 201
    valid_rec = rec_res.get_json()["record"]
    assert valid_rec["validation_status"] == "valid"

    # 2 & 3 & 4. Upload scanned image with missing information -> detect 'Not Detected' and missing fields
    png_path = os.path.join(client.tmp_dir, "scanned_missing.png")
    _create_sample_scan_png(
        png_path,
        "Scanned Incomplete Record",
        {
            "owner_name": "Rameshwar Tiwari",
            "khasra_number": "640/1",
            "village_name": "Bilha",
            "district": "Bilaspur",
            "state": "Chhattisgarh",
            "land_area": "3.20 Acres",
            "document_registration_number": "REG-CG-2025-7724",
        },
    )
    with open(png_path, "rb") as f:
        up_img = client.post(
            "/api/documents/upload",
            data={"file": (io.BytesIO(f.read()), "scanned_missing.png")},
            headers=op_hdrs,
            content_type="multipart/form-data",
        )
    assert up_img.status_code == 201
    img_doc_id = up_img.get_json()["document"]["id"]

    img_ocr = client.post(f"/api/documents/{img_doc_id}/process-ocr", headers=op_hdrs)
    assert img_ocr.status_code == 200
    img_fields = img_ocr.get_json()["document"]["extracted_fields"]
    assert img_fields["plot_number"] == "Not Detected"
    assert "Rameshwar" in img_fields["owner_name"]

    img_rec_res = client.post(
        "/api/records",
        json={"document_id": img_doc_id, **img_fields},
        headers=op_hdrs,
    )
    assert img_rec_res.status_code == 201
    img_rec = img_rec_res.get_json()["record"]
    assert img_rec["validation_status"] in {"needs_review", "error"}
    assert len(img_rec["validation_issues"]) > 0

    # 5 & 6. Detect duplicate Khasra number in same context & invalid land-area values
    dup_res = client.post(
        "/api/records",
        json={
            "owner_name": "Mahesh Patel",
            "father_husband_name": "Suresh Patel",
            "khasra_number": "512/3",  # Duplicate in Kheda, Haveli, Pune!
            "khata_number": "KH-999",
            "plot_number": "P-99",
            "village_name": "Kheda",
            "tehsil": "Haveli",
            "district": "Pune",
            "state": "Maharashtra",
            "land_area": "-2.0 Hectares",  # Invalid negative area!
            "land_type": "Agricultural",
            "survey_number": "SY-999",
            "document_registration_number": "REG-MH-2025-9999",
        },
        headers=op_hdrs,
    )
    assert dup_res.status_code == 201
    dup_rec = dup_res.get_json()["record"]
    assert dup_rec["validation_status"] == "error"
    codes = {iss["code"] for iss in dup_rec["validation_issues"]}
    assert "DUPLICATE_KHASRA_CONTEXT" in codes
    assert "NON_POSITIVE_LAND_AREA" in codes

    # 7. Edit extracted information (and confirm original_ocr_snapshot preserved)
    edit_res = client.put(
        f"/api/records/{img_rec['id']}",
        json={
            "father_husband_name": "Bhola Nath Tiwari",
            "plot_number": "PL-19",
            "edit_reason": "Added missing fields from manual check",
        },
        headers=op_hdrs,
    )
    assert edit_res.status_code == 200
    edited = edit_res.get_json()["record"]
    assert edited["plot_number"] == "PL-19"
    assert edited["original_ocr_snapshot"]["plot_number"] == "Not Detected"

    # 8. Role check: Operator cannot approve; Admin can approve valid record
    op_approve = client.post(f"/api/records/{valid_rec['id']}/approve", json={"remarks": "Try"}, headers=op_hdrs)
    assert op_approve.status_code == 403

    admin_approve = client.post(
        f"/api/records/{valid_rec['id']}/approve",
        json={"remarks": "Verified against original Khatauni"},
        headers=admin_hdrs,
    )
    assert admin_approve.status_code == 200
    assert admin_approve.get_json()["record"]["verification_status"] == "approved"

    # 9. Reject an incorrect record
    admin_reject = client.post(
        f"/api/records/{dup_rec['id']}/reject",
        json={"remarks": "Duplicate Khasra number and negative land area detected."},
        headers=admin_hdrs,
    )
    assert admin_reject.status_code == 200
    assert admin_reject.get_json()["record"]["verification_status"] == "rejected"

    # 10. Search and filter land records
    search_res = client.get("/api/records?q=Ananya&district=Pune&verification_status=approved", headers=op_hdrs)
    assert search_res.status_code == 200
    assert search_res.get_json()["total"] == 1
    assert search_res.get_json()["records"][0]["khasra_number"] == "512/3"

    # 11. Generate PDF and CSV reports
    csv_res = client.get("/api/records/export/csv", headers=op_hdrs)
    assert csv_res.status_code == 200
    assert "Ananya Deshmukh" in csv_res.data.decode("utf-8")

    pdf_res = client.get("/api/records/export/pdf", headers=op_hdrs)
    assert pdf_res.status_code == 200
    assert pdf_res.data.startswith(b"%PDF")
