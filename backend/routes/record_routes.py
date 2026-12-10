from datetime import datetime, timezone
import json
from flask import Blueprint, Response, g, jsonify, request
from sqlalchemy import or_

from models import Document, LandRecord, VerificationHistory, db
from ocr.parser import NOT_DETECTED, parse_land_area
from services.auth_utils import role_required, token_required
from services.report_service import generate_records_csv, generate_records_pdf
from validation.validator import validate_land_record

record_bp = Blueprint("records", __name__, url_prefix="/api/records")


def _clean_field(value) -> str:
    if value is None:
        return NOT_DETECTED
    s = str(value).strip()
    return s if s else NOT_DETECTED


def _apply_filtered_query():
    q = (request.args.get("q") or "").strip()
    district = (request.args.get("district") or "").strip()
    tehsil = (request.args.get("tehsil") or "").strip()
    validation_status = (request.args.get("validation_status") or "").strip()
    verification_status = (request.args.get("verification_status") or "").strip()

    query = LandRecord.query
    if q:
        like_pat = f"%{q}%"
        query = query.filter(
            or_(
                LandRecord.owner_name.ilike(like_pat),
                LandRecord.khasra_number.ilike(like_pat),
                LandRecord.village_name.ilike(like_pat),
                LandRecord.document_registration_number.ilike(like_pat),
                LandRecord.khata_number.ilike(like_pat),
            )
        )
    if district:
        query = query.filter(LandRecord.district.ilike(district))
    if tehsil:
        query = query.filter(LandRecord.tehsil.ilike(tehsil))
    if validation_status:
        query = query.filter(LandRecord.validation_status == validation_status)
    if verification_status:
        query = query.filter(LandRecord.verification_status == verification_status)
    return query


@record_bp.route("", methods=["GET"])
@token_required
def list_records():
    page = max(1, request.args.get("page", 1, type=int))
    per_page = min(100, max(1, request.args.get("per_page", 15, type=int)))
    sort_by = request.args.get("sort_by", "created_at")
    sort_dir = request.args.get("sort_dir", "desc").lower()

    sortable = {
        "id": LandRecord.id,
        "owner_name": LandRecord.owner_name,
        "khasra_number": LandRecord.khasra_number,
        "village_name": LandRecord.village_name,
        "district": LandRecord.district,
        "validation_status": LandRecord.validation_status,
        "validation_score": LandRecord.validation_score,
        "verification_status": LandRecord.verification_status,
        "created_at": LandRecord.created_at,
    }
    sort_col = sortable.get(sort_by, LandRecord.created_at)
    order_expr = sort_col.asc() if sort_dir == "asc" else sort_col.desc()

    query = _apply_filtered_query()
    pagination = query.order_by(order_expr).paginate(page=page, per_page=per_page, error_out=False)

    # Distinct filter options
    all_districts = sorted(
        {
            d[0]
            for d in db.session.query(LandRecord.district).distinct().all()
            if d[0] and d[0] != NOT_DETECTED
        }
    )
    all_tehsils = sorted(
        {
            t[0]
            for t in db.session.query(LandRecord.tehsil).distinct().all()
            if t[0] and t[0] != NOT_DETECTED
        }
    )

    return jsonify(
        {
            "records": [r.to_dict() for r in pagination.items],
            "total": pagination.total,
            "page": page,
            "pages": pagination.pages,
            "per_page": per_page,
            "filters": {
                "districts": all_districts,
                "tehsils": all_tehsils,
            },
        }
    ), 200


@record_bp.route("", methods=["POST"])
@token_required
def create_record():
    data = request.get_json(silent=True) or {}
    document_id = data.get("document_id")

    doc = None
    ocr_snapshot = None
    raw_ocr_text = None
    if document_id is not None:
        doc = db.session.get(Document, document_id)
        if not doc:
            return jsonify({"error": f"Referenced document #{document_id} does not exist."}), 404
        if doc.land_record:
            return jsonify({"error": f"Document #{document_id} is already linked to Land Record #{doc.land_record.id}."}), 409
        if doc.extracted_json:
            ocr_snapshot = json.loads(doc.extracted_json)
        raw_ocr_text = doc.raw_ocr_text

    fields = {field: _clean_field(data.get(field)) for field in LandRecord.STANDARD_FIELDS}
    area_num, area_unit = parse_land_area(fields["land_area"])

    existing_records = LandRecord.query.all()
    val_result = validate_land_record(
        fields,
        existing_records=existing_records,
        ocr_snapshot=ocr_snapshot,
        raw_ocr_text=raw_ocr_text,
    )

    rec = LandRecord(
        document_id=doc.id if doc else None,
        created_by_id=g.current_user.id,
        owner_name=fields["owner_name"],
        father_husband_name=fields["father_husband_name"],
        khasra_number=fields["khasra_number"],
        khata_number=fields["khata_number"],
        plot_number=fields["plot_number"],
        village_name=fields["village_name"],
        tehsil=fields["tehsil"],
        district=fields["district"],
        state=fields["state"],
        land_area=fields["land_area"],
        land_area_numeric=area_num,
        land_area_unit=area_unit,
        land_type=fields["land_type"],
        survey_number=fields["survey_number"],
        document_registration_number=fields["document_registration_number"],
        original_ocr_snapshot=json.dumps(ocr_snapshot) if ocr_snapshot else None,
        field_verification_status=json.dumps({}),
        validation_status=val_result["validation_status"],
        validation_score=val_result["validation_score"],
        validation_issues=json.dumps(val_result["issues"]),
        verification_status="pending",
        remarks=(data.get("remarks") or "").strip() or None,
        is_sample=False,
    )
    db.session.add(rec)
    db.session.flush()

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="created",
            previous_values=json.dumps(ocr_snapshot) if ocr_snapshot else None,
            new_values=json.dumps(fields),
            remarks="Digitized record saved and validated.",
        )
    )
    db.session.commit()

    return jsonify({"message": "Land record saved and validated.", "record": rec.to_dict(include_history=True)}), 201


@record_bp.route("/<int:record_id>", methods=["GET"])
@token_required
def get_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    return jsonify({"record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>", methods=["PUT"])
@token_required
def update_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    data = request.get_json(silent=True) or {}

    prev_values = rec.fields_dict()
    new_values = {}
    changed_fields = {}

    for field in LandRecord.STANDARD_FIELDS:
        if field in data:
            cleaned = _clean_field(data[field])
            new_values[field] = cleaned
            if cleaned != prev_values[field]:
                changed_fields[field] = {"old": prev_values[field], "new": cleaned}
            setattr(rec, field, cleaned)
        else:
            new_values[field] = prev_values[field]

    area_num, area_unit = parse_land_area(rec.land_area)
    rec.land_area_numeric = area_num
    rec.land_area_unit = area_unit

    if "remarks" in data:
        rec.remarks = (data.get("remarks") or "").strip() or None

    ocr_snapshot = json.loads(rec.original_ocr_snapshot) if rec.original_ocr_snapshot else None
    raw_ocr_text = rec.document.raw_ocr_text if rec.document else None
    existing_records = LandRecord.query.all()

    val_result = validate_land_record(
        new_values,
        existing_records=existing_records,
        record_id=rec.id,
        ocr_snapshot=ocr_snapshot,
        raw_ocr_text=raw_ocr_text,
    )
    rec.validation_status = val_result["validation_status"]
    rec.validation_score = val_result["validation_score"]
    rec.validation_issues = json.dumps(val_result["issues"])

    # If a previously approved/rejected record is modified, revert to pending verification
    if changed_fields and rec.verification_status in {"approved", "rejected"}:
        rec.verification_status = "pending"
        rec.verified_by_id = None
        rec.verified_at = None

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="edited",
            previous_values=json.dumps({k: v["old"] for k, v in changed_fields.items()}) if changed_fields else None,
            new_values=json.dumps({k: v["new"] for k, v in changed_fields.items()}) if changed_fields else None,
            remarks=(data.get("edit_reason") or data.get("remarks") or "Record fields updated and re-validated.").strip(),
        )
    )
    db.session.commit()

    return jsonify({"message": "Land record updated and re-validated.", "record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>/validate", methods=["POST"])
@token_required
def revalidate_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    ocr_snapshot = json.loads(rec.original_ocr_snapshot) if rec.original_ocr_snapshot else None
    raw_ocr_text = rec.document.raw_ocr_text if rec.document else None
    existing_records = LandRecord.query.all()

    val_result = validate_land_record(
        rec.fields_dict(),
        existing_records=existing_records,
        record_id=rec.id,
        ocr_snapshot=ocr_snapshot,
        raw_ocr_text=raw_ocr_text,
    )
    rec.validation_status = val_result["validation_status"]
    rec.validation_score = val_result["validation_score"]
    rec.validation_issues = json.dumps(val_result["issues"])

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="validated",
            remarks=f"Validation re-run: {val_result['validation_status']} (Score {val_result['validation_score']}%).",
        )
    )
    db.session.commit()
    return jsonify({"message": "Validation completed.", "record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>/verify-field", methods=["POST"])
@role_required("admin")
def verify_individual_field(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    data = request.get_json(silent=True) or {}
    field = data.get("field")
    verified = bool(data.get("verified", True))

    if field not in LandRecord.STANDARD_FIELDS:
        return jsonify({"error": "Invalid land-record field name."}), 400

    status_map = json.loads(rec.field_verification_status) if rec.field_verification_status else {}
    status_map[field] = {
        "verified": verified,
        "verified_by": g.current_user.full_name,
        "verified_at": datetime.now(timezone.utc).isoformat(),
    }
    rec.field_verification_status = json.dumps(status_map)

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="field_verified",
            new_values=json.dumps({field: verified}),
            remarks=f"Field '{field}' marked as {'verified' if verified else 'unverified'}.",
        )
    )
    db.session.commit()
    return jsonify({"message": "Field verification updated.", "record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>/approve", methods=["POST"])
@role_required("admin")
def approve_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    data = request.get_json(silent=True) or {}
    remarks = (data.get("remarks") or "").strip()
    override = bool(data.get("override_errors", False))

    if rec.validation_status == "error" and not override:
        return (
            jsonify(
                {
                    "error": "Cannot approve a record with critical Red validation errors. Resolve the errors first or provide an administrative override with remarks.",
                }
            ),
            400,
        )
    if rec.validation_status == "error" and override and len(remarks) < 5:
        return jsonify({"error": "Administrative remarks (min 5 chars) are required to override validation errors."}), 400

    rec.verification_status = "approved"
    rec.verified_by_id = g.current_user.id
    rec.verified_at = datetime.now(timezone.utc)
    if remarks:
        rec.remarks = remarks

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="approved",
            remarks=remarks or "Record verified and approved by Administrator.",
        )
    )
    db.session.commit()
    return jsonify({"message": "Land record approved.", "record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>/reject", methods=["POST"])
@role_required("admin")
def reject_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    data = request.get_json(silent=True) or {}
    remarks = (data.get("remarks") or "").strip()

    if len(remarks) < 5:
        return jsonify({"error": "Rejection remarks (at least 5 characters) are required."}), 400

    rec.verification_status = "rejected"
    rec.verified_by_id = g.current_user.id
    rec.verified_at = datetime.now(timezone.utc)
    rec.remarks = remarks

    db.session.add(
        VerificationHistory(
            land_record_id=rec.id,
            user_id=g.current_user.id,
            action="rejected",
            remarks=remarks,
        )
    )
    db.session.commit()
    return jsonify({"message": "Land record rejected.", "record": rec.to_dict(include_history=True)}), 200


@record_bp.route("/<int:record_id>", methods=["DELETE"])
@role_required("admin")
def delete_record(record_id):
    rec = LandRecord.query.get_or_404(record_id)
    db.session.delete(rec)
    db.session.commit()
    return jsonify({"message": f"Land record #{record_id} deleted permanently."}), 200


@record_bp.route("/export/csv", methods=["GET"])
@token_required
def export_csv():
    records = _apply_filtered_query().order_by(LandRecord.created_at.desc()).all()
    csv_data = generate_records_csv(records)
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=land_records_report.csv"},
    )


@record_bp.route("/export/pdf", methods=["GET"])
@token_required
def export_pdf():
    records = _apply_filtered_query().order_by(LandRecord.created_at.desc()).all()
    total = len(records)
    valid_count = sum(1 for r in records if r.validation_status == "valid")
    review_count = sum(1 for r in records if r.validation_status == "needs_review")
    error_count = sum(1 for r in records if r.validation_status == "error")
    approved_count = sum(1 for r in records if r.verification_status == "approved")

    summary = {
        "total_documents": Document.query.count(),
        "total_records": total,
        "valid_records": valid_count,
        "needs_review_records": review_count,
        "error_records": error_count,
        "approved_records": approved_count,
        "validation_success_rate": round((valid_count / total) * 100, 1) if total else 0.0,
    }
    pdf_bytes = generate_records_pdf(records, summary)
    return Response(
        pdf_bytes,
        mimetype="application/pdf",
        headers={"Content-Disposition": "attachment; filename=land_records_official_report.pdf"},
    )
