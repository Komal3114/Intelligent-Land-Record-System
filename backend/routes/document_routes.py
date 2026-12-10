from datetime import datetime, timezone
import json
import os
import uuid
from flask import Blueprint, current_app, g, jsonify, request, send_file
from werkzeug.utils import secure_filename

from models import Document, LandRecord, SystemSetting, db
from ocr.extractor import process_document_ocr
from services.auth_utils import token_required
from validation.validator import validate_land_record

document_bp = Blueprint("documents", __name__, url_prefix="/api/documents")


def _allowed_file(filename: str) -> bool:
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_EXTENSIONS"]


def _get_max_upload_bytes() -> int:
    setting = SystemSetting.query.filter_by(key="max_upload_mb").first()
    try:
        mb = int(setting.value) if setting else 16
    except ValueError:
        mb = 16
    return max(1, mb) * 1024 * 1024


def _get_ocr_engine_pref() -> str:
    setting = SystemSetting.query.filter_by(key="ocr_engine").first()
    return setting.value if setting else "auto"


@document_bp.route("", methods=["GET"])
@token_required
def list_documents():
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 20, type=int)))
    status = request.args.get("status", "").strip()
    query = Document.query
    if status:
        query = query.filter(Document.processing_status == status)
    pagination = query.order_by(Document.created_at.desc()).paginate(page=page, per_page=per_page, error_out=False)
    return jsonify(
        {
            "documents": [d.to_dict() for d in pagination.items],
            "total": pagination.total,
            "page": page,
            "pages": pagination.pages,
        }
    ), 200


@document_bp.route("/upload", methods=["POST"])
@token_required
def upload_document():
    if "file" not in request.files:
        return jsonify({"error": "No file part found in upload request."}), 400

    file = request.files["file"]
    if not file or not file.filename:
        return jsonify({"error": "No file selected for upload."}), 400

    if not _allowed_file(file.filename):
        return jsonify({"error": "Unsupported file format. Only PDF, JPG, JPEG, and PNG files are allowed."}), 400

    # Measure file size safely
    file.seek(0, os.SEEK_END)
    file_size = file.tell()
    file.seek(0)

    if file_size == 0:
        return jsonify({"error": "Uploaded file is empty (0 bytes)."}), 400

    max_bytes = _get_max_upload_bytes()
    if file_size > max_bytes:
        return jsonify({"error": f"File exceeds maximum limit of {max_bytes // (1024 * 1024)} MB."}), 400

    safe_orig = secure_filename(file.filename) or "document"
    ext = safe_orig.rsplit(".", 1)[1].lower()
    unique_id = uuid.uuid4().hex[:12]
    stored_name = f"{unique_id}_{safe_orig}"
    file_path = os.path.join(current_app.config["UPLOAD_FOLDER"], stored_name)
    file.save(file_path)

    doc = Document(
        original_filename=file.filename,
        stored_filename=stored_name,
        file_path=file_path,
        file_type=ext,
        file_size=file_size,
        uploaded_by_id=g.current_user.id,
        processing_status="uploaded",
    )
    db.session.add(doc)
    db.session.commit()

    return jsonify({"message": "Document uploaded securely.", "document": doc.to_dict()}), 201


@document_bp.route("/<int:doc_id>/process-ocr", methods=["POST"])
@token_required
def run_ocr(doc_id):
    doc = Document.query.get_or_404(doc_id)
    doc.processing_status = "processing"
    doc.error_message = None
    db.session.commit()

    preview_filename = f"{os.path.splitext(doc.stored_filename)[0]}_preview.png"
    preview_path = os.path.join(current_app.config["PREVIEW_FOLDER"], preview_filename)
    engine_pref = request.args.get("engine") or _get_ocr_engine_pref()

    try:
        result = process_document_ocr(
            file_path=doc.file_path,
            preview_output_path=preview_path,
            engine_pref=engine_pref,
        )
    except Exception as exc:
        doc.processing_status = "failed"
        doc.error_message = str(exc)
        db.session.commit()
        return jsonify({"error": f"OCR processing failed: {exc}", "document": doc.to_dict()}), 422

    doc.processing_status = "processed"
    doc.raw_ocr_text = result["raw_text"]
    doc.extracted_json = json.dumps(result["extracted_fields"])
    doc.ocr_confidence = result["confidence"]
    doc.ocr_engine_used = result["engine_used"]
    doc.preview_path = result["preview_path"]
    doc.preprocessing_info = json.dumps(result["preprocessing_info"])
    doc.processed_at = datetime.now(timezone.utc)
    doc.error_message = None
    db.session.commit()

    existing = LandRecord.query.all()
    preview_validation = validate_land_record(
        result["extracted_fields"],
        existing_records=existing,
        ocr_snapshot=result["extracted_fields"],
        raw_ocr_text=result["raw_text"],
    )

    return jsonify(
        {
            "message": "OCR extraction completed.",
            "document": doc.to_dict(),
            "preview_validation": preview_validation,
        }
    ), 200


@document_bp.route("/<int:doc_id>", methods=["GET"])
@token_required
def get_document(doc_id):
    doc = Document.query.get_or_404(doc_id)
    return jsonify({"document": doc.to_dict()}), 200


@document_bp.route("/<int:doc_id>/file", methods=["GET"])
@token_required
def get_document_file(doc_id):
    doc = Document.query.get_or_404(doc_id)
    if not os.path.exists(doc.file_path):
        return jsonify({"error": "Document file not found on server storage."}), 404
    return send_file(doc.file_path, download_name=doc.original_filename, as_attachment=False)


@document_bp.route("/<int:doc_id>/preview", methods=["GET"])
@token_required
def get_document_preview(doc_id):
    doc = Document.query.get_or_404(doc_id)
    target = doc.preview_path if doc.preview_path and os.path.exists(doc.preview_path) else doc.file_path
    if not os.path.exists(target):
        return jsonify({"error": "Preview image not available."}), 404
    return send_file(target, as_attachment=False)
