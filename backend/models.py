from datetime import datetime, timezone
import json
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()


def utcnow():
    return datetime.now(timezone.utc)


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    full_name = db.Column(db.String(150), nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(150), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(30), nullable=False, default="operator")  # 'admin' or 'operator'
    department = db.Column(db.String(120), default="Revenue & Land Records")
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    last_login = db.Column(db.DateTime, nullable=True)

    documents = db.relationship("Document", back_populates="uploaded_by", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "full_name": self.full_name,
            "username": self.username,
            "email": self.email,
            "role": self.role,
            "department": self.department,
            "is_active": self.is_active,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "last_login": self.last_login.isoformat() if self.last_login else None,
        }


class Document(db.Model):
    __tablename__ = "documents"

    id = db.Column(db.Integer, primary_key=True)
    original_filename = db.Column(db.String(255), nullable=False)
    stored_filename = db.Column(db.String(255), nullable=False, unique=True)
    file_path = db.Column(db.String(500), nullable=False)
    preview_path = db.Column(db.String(500), nullable=True)
    file_type = db.Column(db.String(20), nullable=False)
    file_size = db.Column(db.Integer, nullable=False)
    uploaded_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    processing_status = db.Column(db.String(30), default="uploaded", nullable=False)  # uploaded, processing, processed, failed
    ocr_engine_used = db.Column(db.String(50), nullable=True)
    ocr_confidence = db.Column(db.Float, nullable=True)
    raw_ocr_text = db.Column(db.Text, nullable=True)
    extracted_json = db.Column(db.Text, nullable=True)
    preprocessing_info = db.Column(db.Text, nullable=True)
    error_message = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    processed_at = db.Column(db.DateTime, nullable=True)

    uploaded_by = db.relationship("User", back_populates="documents")
    land_record = db.relationship("LandRecord", back_populates="document", uselist=False, lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "original_filename": self.original_filename,
            "stored_filename": self.stored_filename,
            "file_type": self.file_type,
            "file_size": self.file_size,
            "uploaded_by_id": self.uploaded_by_id,
            "uploaded_by_name": self.uploaded_by.full_name if self.uploaded_by else None,
            "processing_status": self.processing_status,
            "ocr_engine_used": self.ocr_engine_used,
            "ocr_confidence": self.ocr_confidence,
            "raw_ocr_text": self.raw_ocr_text,
            "extracted_fields": json.loads(self.extracted_json) if self.extracted_json else None,
            "preprocessing_info": json.loads(self.preprocessing_info) if self.preprocessing_info else None,
            "error_message": self.error_message,
            "has_preview": bool(self.preview_path),
            "land_record_id": self.land_record.id if self.land_record else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "processed_at": self.processed_at.isoformat() if self.processed_at else None,
        }


class LandRecord(db.Model):
    __tablename__ = "land_records"

    id = db.Column(db.Integer, primary_key=True)
    document_id = db.Column(db.Integer, db.ForeignKey("documents.id"), nullable=True, unique=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    verified_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # 13 Standard Land Record Fields
    owner_name = db.Column(db.String(200), nullable=False, default="Not Detected")
    father_husband_name = db.Column(db.String(200), nullable=False, default="Not Detected")
    khasra_number = db.Column(db.String(100), nullable=False, default="Not Detected", index=True)
    khata_number = db.Column(db.String(100), nullable=False, default="Not Detected")
    plot_number = db.Column(db.String(100), nullable=False, default="Not Detected")
    village_name = db.Column(db.String(150), nullable=False, default="Not Detected", index=True)
    tehsil = db.Column(db.String(150), nullable=False, default="Not Detected", index=True)
    district = db.Column(db.String(150), nullable=False, default="Not Detected", index=True)
    state = db.Column(db.String(150), nullable=False, default="Not Detected")
    land_area = db.Column(db.String(100), nullable=False, default="Not Detected")
    land_area_numeric = db.Column(db.Float, nullable=True)
    land_area_unit = db.Column(db.String(40), nullable=True)
    land_type = db.Column(db.String(100), nullable=False, default="Not Detected")
    survey_number = db.Column(db.String(100), nullable=False, default="Not Detected")
    document_registration_number = db.Column(db.String(120), nullable=False, default="Not Detected", index=True)

    # Preserves original OCR snapshot without altering original ownership data
    original_ocr_snapshot = db.Column(db.Text, nullable=True)
    field_verification_status = db.Column(db.Text, nullable=True)

    # Validation & Verification
    validation_status = db.Column(db.String(30), default="needs_review", nullable=False, index=True)  # valid, needs_review, error
    validation_score = db.Column(db.Integer, default=0, nullable=False)
    validation_issues = db.Column(db.Text, nullable=True)  # JSON list
    verification_status = db.Column(db.String(30), default="pending", nullable=False, index=True)  # pending, approved, rejected
    remarks = db.Column(db.Text, nullable=True)
    is_sample = db.Column(db.Boolean, default=False, nullable=False)

    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    verified_at = db.Column(db.DateTime, nullable=True)

    document = db.relationship("Document", back_populates="land_record")
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    verified_by = db.relationship("User", foreign_keys=[verified_by_id])
    history = db.relationship(
        "VerificationHistory",
        back_populates="land_record",
        cascade="all, delete-orphan",
        order_by="VerificationHistory.created_at.desc()",
        lazy=True,
    )

    STANDARD_FIELDS = [
        "owner_name",
        "father_husband_name",
        "khasra_number",
        "khata_number",
        "plot_number",
        "village_name",
        "tehsil",
        "district",
        "state",
        "land_area",
        "land_type",
        "survey_number",
        "document_registration_number",
    ]

    def fields_dict(self):
        return {field: getattr(self, field) for field in self.STANDARD_FIELDS}

    def to_dict(self, include_history=False):
        data = {
            "id": self.id,
            "document_id": self.document_id,
            "created_by_id": self.created_by_id,
            "created_by_name": self.created_by.full_name if self.created_by else None,
            "verified_by_id": self.verified_by_id,
            "verified_by_name": self.verified_by.full_name if self.verified_by else None,
            "owner_name": self.owner_name,
            "father_husband_name": self.father_husband_name,
            "khasra_number": self.khasra_number,
            "khata_number": self.khata_number,
            "plot_number": self.plot_number,
            "village_name": self.village_name,
            "tehsil": self.tehsil,
            "district": self.district,
            "state": self.state,
            "land_area": self.land_area,
            "land_area_numeric": self.land_area_numeric,
            "land_area_unit": self.land_area_unit,
            "land_type": self.land_type,
            "survey_number": self.survey_number,
            "document_registration_number": self.document_registration_number,
            "original_ocr_snapshot": json.loads(self.original_ocr_snapshot) if self.original_ocr_snapshot else None,
            "field_verification_status": json.loads(self.field_verification_status) if self.field_verification_status else {},
            "validation_status": self.validation_status,
            "validation_score": self.validation_score,
            "validation_issues": json.loads(self.validation_issues) if self.validation_issues else [],
            "verification_status": self.verification_status,
            "remarks": self.remarks,
            "is_sample": self.is_sample,
            "document": self.document.to_dict() if self.document else None,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "verified_at": self.verified_at.isoformat() if self.verified_at else None,
        }
        if include_history:
            data["history"] = [h.to_dict() for h in self.history]
        return data


class VerificationHistory(db.Model):
    __tablename__ = "verification_history"

    id = db.Column(db.Integer, primary_key=True)
    land_record_id = db.Column(db.Integer, db.ForeignKey("land_records.id"), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    previous_values = db.Column(db.Text, nullable=True)
    new_values = db.Column(db.Text, nullable=True)
    remarks = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=utcnow, nullable=False)

    land_record = db.relationship("LandRecord", back_populates="history")
    user = db.relationship("User")

    def to_dict(self):
        return {
            "id": self.id,
            "land_record_id": self.land_record_id,
            "user_id": self.user_id,
            "user_name": self.user.full_name if self.user else "System",
            "user_role": self.user.role if self.user else None,
            "action": self.action,
            "previous_values": json.loads(self.previous_values) if self.previous_values else None,
            "new_values": json.loads(self.new_values) if self.new_values else None,
            "remarks": self.remarks,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }


class SystemSetting(db.Model):
    __tablename__ = "system_settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(100), unique=True, nullable=False, index=True)
    value = db.Column(db.Text, nullable=False)
    description = db.Column(db.String(300), nullable=True)
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow, nullable=False)
    updated_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
            "description": self.description,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
