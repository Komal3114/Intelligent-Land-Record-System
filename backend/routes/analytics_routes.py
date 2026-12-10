from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
import json
from flask import Blueprint, g, jsonify, request
from models import Document, LandRecord, SystemSetting, db
from ocr.parser import NOT_DETECTED
from services.auth_utils import role_required, token_required

analytics_bp = Blueprint("analytics", __name__, url_prefix="/api")


@analytics_bp.route("/analytics/dashboard", methods=["GET"])
@token_required
def dashboard_stats():
    total_documents = Document.query.count()
    records = LandRecord.query.order_by(LandRecord.created_at.desc()).all()
    total_records = len(records)

    approved_count = sum(1 for r in records if r.verification_status == "approved")
    pending_count = sum(1 for r in records if r.verification_status == "pending")
    rejected_count = sum(1 for r in records if r.verification_status == "rejected")

    valid_count = sum(1 for r in records if r.validation_status == "valid")
    needs_review_count = sum(1 for r in records if r.validation_status == "needs_review")
    error_count = sum(1 for r in records if r.validation_status == "error")

    # Monthly document processing over last 6 months (including current month)
    now = datetime.now(timezone.utc)
    month_buckets = []
    for offset in range(5, -1, -1):
        # Compute month start cleanly
        year = now.year
        month = now.month - offset
        while month <= 0:
            month += 12
            year -= 1
        label = datetime(year, month, 1).strftime("%b %Y")
        month_buckets.append({"key": f"{year}-{month:02d}", "month": label, "uploaded": 0, "digitized": 0, "errors": 0})

    bucket_map = {b["key"]: b for b in month_buckets}
    for doc in Document.query.all():
        if doc.created_at:
            k = doc.created_at.strftime("%Y-%m")
            if k in bucket_map:
                bucket_map[k]["uploaded"] += 1
    for rec in records:
        if rec.created_at:
            k = rec.created_at.strftime("%Y-%m")
            if k in bucket_map:
                bucket_map[k]["digitized"] += 1
                if rec.validation_status == "error":
                    bucket_map[k]["errors"] += 1

    verification_pie = [
        {"name": "Verified / Approved", "value": approved_count, "color": "#16A34A"},
        {"name": "Pending Review", "value": pending_count, "color": "#F59E0B"},
        {"name": "Rejected", "value": rejected_count, "color": "#DC2626"},
    ]

    validation_pie = [
        {"name": "Valid", "value": valid_count, "color": "#16A34A"},
        {"name": "Needs Manual Review", "value": needs_review_count, "color": "#F59E0B"},
        {"name": "Error Detected", "value": error_count, "color": "#DC2626"},
    ]

    recent_documents = [d.to_dict() for d in Document.query.order_by(Document.created_at.desc()).limit(6).all()]
    recent_records = [r.to_dict() for r in records[:6]]

    return jsonify(
        {
            "kpis": {
                "total_documents_uploaded": total_documents,
                "successfully_digitized": total_records,
                "approved_records": approved_count,
                "pending_verification": pending_count,
                "rejected_records": rejected_count,
                "validation_valid": valid_count,
                "validation_needs_review": needs_review_count,
                "validation_errors": error_count,
                "validation_success_rate": round((valid_count / total_records) * 100, 1) if total_records else 0.0,
            },
            "monthly_processing": month_buckets,
            "verification_distribution": verification_pie,
            "validation_distribution": validation_pie,
            "recent_documents": recent_documents,
            "recent_records": recent_records,
        }
    ), 200


@analytics_bp.route("/analytics/reports", methods=["GET"])
@token_required
def reports_analytics():
    total_documents = Document.query.count()
    records = LandRecord.query.all()
    total_records = len(records)

    valid_count = sum(1 for r in records if r.validation_status == "valid")
    review_count = sum(1 for r in records if r.validation_status == "needs_review")
    error_count = sum(1 for r in records if r.validation_status == "error")
    approved_count = sum(1 for r in records if r.verification_status == "approved")
    pending_count = sum(1 for r in records if r.verification_status == "pending")
    rejected_count = sum(1 for r in records if r.verification_status == "rejected")

    # District-wise distribution
    district_counts = defaultdict(lambda: {"district": "", "total": 0, "valid": 0, "needs_review": 0, "error": 0})
    for r in records:
        d_name = r.district if r.district and r.district != NOT_DETECTED else "Unspecified"
        district_counts[d_name]["district"] = d_name
        district_counts[d_name]["total"] += 1
        district_counts[d_name][r.validation_status] += 1

    district_distribution = sorted(district_counts.values(), key=lambda x: x["total"], reverse=True)

    # Land type distribution
    land_type_counter = Counter(
        r.land_type if r.land_type and r.land_type != NOT_DETECTED else "Unspecified" for r in records
    )
    land_type_distribution = [{"name": k, "value": v} for k, v in land_type_counter.most_common()]

    # Issue frequency breakdown
    issue_counter = Counter()
    for r in records:
        issues = json.loads(r.validation_issues) if r.validation_issues else []
        for iss in issues:
            issue_counter[iss.get("title", "Unknown Issue")] += 1
    top_issues = [{"issue": k, "count": v} for k, v in issue_counter.most_common(8)]

    # Monthly trend (same 6-month window)
    now = datetime.now(timezone.utc)
    monthly = []
    for offset in range(5, -1, -1):
        year = now.year
        month = now.month - offset
        while month <= 0:
            month += 12
            year -= 1
        monthly.append({"key": f"{year}-{month:02d}", "month": datetime(year, month, 1).strftime("%b %Y"), "documents": 0, "records": 0, "valid": 0})
    m_map = {m["key"]: m for m in monthly}
    for doc in Document.query.all():
        if doc.created_at and doc.created_at.strftime("%Y-%m") in m_map:
            m_map[doc.created_at.strftime("%Y-%m")]["documents"] += 1
    for r in records:
        if r.created_at and r.created_at.strftime("%Y-%m") in m_map:
            m_map[r.created_at.strftime("%Y-%m")]["records"] += 1
            if r.validation_status == "valid":
                m_map[r.created_at.strftime("%Y-%m")]["valid"] += 1

    docs = Document.query.filter(Document.ocr_confidence.isnot(None)).all()
    avg_ocr_conf = round(sum(d.ocr_confidence for d in docs) / len(docs), 1) if docs else 0.0

    return jsonify(
        {
            "summary": {
                "total_documents_uploaded": total_documents,
                "total_records_digitized": total_records,
                "successfully_validated_records": valid_count,
                "records_requiring_manual_verification": review_count + pending_count,
                "records_with_detected_errors": error_count,
                "approved_records": approved_count,
                "rejected_records": rejected_count,
                "validation_success_percentage": round((valid_count / total_records) * 100, 1) if total_records else 0.0,
                "average_ocr_confidence": avg_ocr_conf,
            },
            "monthly_statistics": monthly,
            "district_distribution": district_distribution,
            "land_type_distribution": land_type_distribution,
            "top_validation_issues": top_issues,
        }
    ), 200


@analytics_bp.route("/settings", methods=["GET"])
@token_required
def get_settings():
    settings = SystemSetting.query.order_by(SystemSetting.key.asc()).all()
    return jsonify({"settings": [s.to_dict() for s in settings]}), 200


@analytics_bp.route("/settings", methods=["PUT"])
@role_required("admin")
def update_settings():
    data = request.get_json(silent=True) or {}
    updates = data.get("settings") or {}
    if not isinstance(updates, dict):
        return jsonify({"error": "Invalid settings payload."}), 400

    for key, val in updates.items():
        setting = SystemSetting.query.filter_by(key=key).first()
        if setting:
            setting.value = str(val)
            setting.updated_by_id = g.current_user.id

    db.session.commit()
    settings = SystemSetting.query.order_by(SystemSetting.key.asc()).all()
    return jsonify({"message": "System settings updated.", "settings": [s.to_dict() for s in settings]}), 200
