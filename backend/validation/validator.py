import re
from difflib import SequenceMatcher
from ocr.parser import NOT_DETECTED, parse_land_area

MANDATORY_FIELDS = {
    "owner_name": "Owner Name",
    "khasra_number": "Khasra Number",
    "village_name": "Village Name",
    "district": "District",
    "land_area": "Land Area",
    "document_registration_number": "Document Registration Number",
}

RECOMMENDED_FIELDS = {
    "father_husband_name": "Father's/Husband's Name",
    "khata_number": "Khata Number",
    "plot_number": "Plot Number",
    "tehsil": "Tehsil",
    "state": "State",
    "land_type": "Land Type",
    "survey_number": "Survey Number",
}

VALID_AREA_UNITS = {
    "hectare",
    "hectares",
    "ha",
    "acre",
    "acres",
    "bigha",
    "biswa",
    "sq.ft",
    "sqft",
    "sq ft",
    "sq.m",
    "sqm",
    "sq m",
    "gunta",
    "cent",
    "cents",
    "kanal",
    "marla",
}


def _is_missing(val: str) -> bool:
    if val is None:
        return True
    s = str(val).strip()
    return not s or s.lower() in {"not detected", "n/a", "na", "-", "none", "null"}


def _norm(val: str) -> str:
    if not val:
        return ""
    return re.sub(r"\s+", " ", str(val).strip().lower())


def _norm_code(val: str) -> str:
    if not val:
        return ""
    return re.sub(r"[^a-z0-9/]", "", str(val).strip().lower())


def _add_issue(issues: list, code: str, severity: str, field: str, title: str, explanation: str):
    issues.append(
        {
            "code": code,
            "severity": severity,  # 'error' | 'warning'
            "field": field,
            "title": title,
            "explanation": explanation,
        }
    )


def validate_land_record(
    record_data: dict,
    existing_records: list,
    record_id: int = None,
    ocr_snapshot: dict = None,
    raw_ocr_text: str = None,
) -> dict:
    """
    Runs comprehensive rule-based validation on land record fields.
    Returns:
      {
        "validation_status": "valid" | "needs_review" | "error",
        "validation_score": int (0-100),
        "issues": [...]
      }
    """
    issues = []

    # 1. Missing mandatory fields
    for field, label in MANDATORY_FIELDS.items():
        if _is_missing(record_data.get(field)):
            _add_issue(
                issues,
                code=f"MISSING_{field.upper()}",
                severity="error",
                field=field,
                title=f"Missing Mandatory Field: {label}",
                explanation=f"{label} is required for legal land-record indexing and could not be verified (currently '{record_data.get(field) or NOT_DETECTED}').",
            )

    # 2. Missing recommended / supplementary fields -> Needs Manual Review
    for field, label in RECOMMENDED_FIELDS.items():
        if _is_missing(record_data.get(field)):
            _add_issue(
                issues,
                code=f"INCOMPLETE_{field.upper()}",
                severity="warning",
                field=field,
                title=f"Missing Supplementary Field: {label}",
                explanation=f"{label} was not detected or not provided. Manual verification is recommended to complete the record.",
            )

    # 3. Missing / invalid owner information
    owner_name = str(record_data.get("owner_name") or "").strip()
    if not _is_missing(owner_name):
        if len(owner_name) < 3:
            _add_issue(
                issues,
                code="INVALID_OWNER_LENGTH",
                severity="error",
                field="owner_name",
                title="Invalid Owner Name",
                explanation=f"Owner Name '{owner_name}' is too short to represent a valid legal landholder name.",
            )
        elif re.search(r"\d", owner_name):
            _add_issue(
                issues,
                code="OWNER_CONTAINS_DIGITS",
                severity="error",
                field="owner_name",
                title="Incorrect Owner Name Format",
                explanation=f"Owner Name '{owner_name}' contains numeric digits, indicating an OCR misread or invalid entry.",
            )

    father_name = str(record_data.get("father_husband_name") or "").strip()
    if not _is_missing(father_name) and re.search(r"\d", father_name):
        _add_issue(
            issues,
            code="GUARDIAN_CONTAINS_DIGITS",
            severity="warning",
            field="father_husband_name",
            title="Suspicious Father's/Husband's Name Format",
            explanation=f"Father's/Husband's Name '{father_name}' contains numeric digits; verify against the original scan.",
        )

    # 4. Field format checks
    khasra = str(record_data.get("khasra_number") or "").strip()
    if not _is_missing(khasra):
        if not re.match(r"^[A-Za-z0-9][A-Za-z0-9/\-]{0,30}$", khasra) or not re.search(r"\d", khasra):
            _add_issue(
                issues,
                code="INVALID_KHASRA_FORMAT",
                severity="error",
                field="khasra_number",
                title="Invalid Khasra Number Format",
                explanation=f"Khasra Number '{khasra}' must be an alphanumeric plot identifier containing digits (e.g., '142', '142/2', 'KH-104').",
            )

    for code_field, label in [
        ("khata_number", "Khata Number"),
        ("plot_number", "Plot Number"),
        ("survey_number", "Survey Number"),
    ]:
        val = str(record_data.get(code_field) or "").strip()
        if not _is_missing(val):
            if not re.match(r"^[A-Za-z0-9][A-Za-z0-9/\-\.]{0,30}$", val) or not re.search(r"\d", val):
                _add_issue(
                    issues,
                    code=f"INVALID_{code_field.upper()}_FORMAT",
                    severity="warning",
                    field=code_field,
                    title=f"Unusual {label} Format",
                    explanation=f"{label} '{val}' does not match standard alphanumeric-numeric formatting.",
                )

    reg_no = str(record_data.get("document_registration_number") or "").strip()
    if not _is_missing(reg_no):
        if len(reg_no) < 4 or not re.search(r"\d", reg_no) or not re.match(r"^[A-Za-z0-9/\-_]+$", reg_no):
            _add_issue(
                issues,
                code="INVALID_REGISTRATION_FORMAT",
                severity="error",
                field="document_registration_number",
                title="Invalid Document Registration Number Format",
                explanation=f"Document Registration Number '{reg_no}' must be at least 4 characters and contain valid registration digits/codes (e.g., 'REG-2024-8841').",
            )

    # 5. Land area validation
    land_area = str(record_data.get("land_area") or "").strip()
    if not _is_missing(land_area):
        area_val, area_unit = parse_land_area(land_area)
        if area_val is None:
            _add_issue(
                issues,
                code="UNPARSEABLE_LAND_AREA",
                severity="error",
                field="land_area",
                title="Invalid Land Area Value",
                explanation=f"Land Area '{land_area}' could not be parsed as a valid numeric measurement.",
            )
        else:
            if area_val <= 0:
                _add_issue(
                    issues,
                    code="NON_POSITIVE_LAND_AREA",
                    severity="error",
                    field="land_area",
                    title="Invalid Non-Positive Land Area",
                    explanation=f"Land Area value ({area_val}) must be strictly greater than zero.",
                )
            elif not area_unit:
                _add_issue(
                    issues,
                    code="MISSING_AREA_UNIT",
                    severity="warning",
                    field="land_area",
                    title="Missing Land Area Unit",
                    explanation=f"Land Area '{land_area}' has no recognized measurement unit (e.g., Hectares, Acres, Bigha, Sq.Ft). Manual review needed.",
                )
            else:
                unit_norm = area_unit.lower().replace(" ", "")
                if unit_norm in {"hectare", "hectares", "ha"} and area_val > 500:
                    _add_issue(
                        issues,
                        code="EXTREME_LAND_AREA",
                        severity="warning",
                        field="land_area",
                        title="Unusually Large Land Area",
                        explanation=f"Land Area '{land_area}' exceeds 500 Hectares for a single parcel. Verify decimal placement against the document.",
                    )
                elif unit_norm in {"acre", "acres"} and area_val > 1000:
                    _add_issue(
                        issues,
                        code="EXTREME_LAND_AREA",
                        severity="warning",
                        field="land_area",
                        title="Unusually Large Land Area",
                        explanation=f"Land Area '{land_area}' exceeds 1,000 Acres for a single parcel. Verify decimal placement.",
                    )

    # 6. Duplicate Khasra Numbers within relevant land-record context (same Village + District [+ Tehsil])
    village_norm = _norm(record_data.get("village_name"))
    tehsil_norm = _norm(record_data.get("tehsil"))
    district_norm = _norm(record_data.get("district"))
    khasra_norm = _norm_code(khasra)

    if khasra_norm and not _is_missing(khasra) and not _is_missing(record_data.get("village_name")):
        for other in existing_records:
            if record_id is not None and other.id == record_id:
                continue
            other_khasra = _norm_code(other.khasra_number)
            if not other_khasra or other_khasra != khasra_norm:
                continue
            other_village = _norm(other.village_name)
            other_district = _norm(other.district)
            other_tehsil = _norm(other.tehsil)

            same_village = bool(village_norm and other_village == village_norm)
            same_district = (not district_norm or not other_district) or (other_district == district_norm)
            same_tehsil = (not tehsil_norm or not other_tehsil) or (other_tehsil == tehsil_norm)

            if same_village and same_district and same_tehsil:
                _add_issue(
                    issues,
                    code="DUPLICATE_KHASRA_CONTEXT",
                    severity="error",
                    field="khasra_number",
                    title="Duplicate Khasra Number in Same Revenue Context",
                    explanation=(
                        f"Khasra Number '{khasra}' already exists in Record #{other.id} for Village '{other.village_name}', "
                        f"District '{other.district}' (Owner: {other.owner_name}). Duplicate parcel numbers in the same revenue village are prohibited."
                    ),
                )
                break

    # 7. Duplicate Document Registration Number
    reg_norm = _norm_code(reg_no)
    if reg_norm and not _is_missing(reg_no):
        for other in existing_records:
            if record_id is not None and other.id == record_id:
                continue
            if _norm_code(other.document_registration_number) == reg_norm:
                _add_issue(
                    issues,
                    code="DUPLICATE_REGISTRATION_NUMBER",
                    severity="error",
                    field="document_registration_number",
                    title="Duplicate Document Registration Number",
                    explanation=(
                        f"Document Registration Number '{reg_no}' is already assigned to Record #{other.id} "
                        f"(Owner: {other.owner_name}, Khasra: {other.khasra_number})."
                    ),
                )
                break

    # 8. Inconsistent Village, Tehsil, and District hierarchy
    if village_norm and district_norm and village_norm == district_norm:
        _add_issue(
            issues,
            code="VILLAGE_EQUALS_DISTRICT",
            severity="warning",
            field="village_name",
            title="Village and District Names Identical",
            explanation=f"Village Name and District are both entered as '{record_data.get('village_name')}'. Verify administrative hierarchy.",
        )

    if village_norm and not _is_missing(record_data.get("village_name")):
        for other in existing_records:
            if record_id is not None and other.id == record_id:
                continue
            if _norm(other.village_name) == village_norm:
                other_dist = _norm(other.district)
                other_teh = _norm(other.tehsil)
                if district_norm and other_dist and district_norm != other_dist and not _is_missing(other.district):
                    _add_issue(
                        issues,
                        code="INCONSISTENT_VILLAGE_DISTRICT",
                        severity="error",
                        field="district",
                        title="Inconsistent Village–District Mapping",
                        explanation=(
                            f"Village '{record_data.get('village_name')}' is mapped to District '{other.district}' in Record #{other.id}, "
                            f"which conflicts with District '{record_data.get('district')}'."
                        ),
                    )
                    break
                if tehsil_norm and other_teh and tehsil_norm != other_teh and not _is_missing(other.tehsil):
                    _add_issue(
                        issues,
                        code="INCONSISTENT_VILLAGE_TEHSIL",
                        severity="warning",
                        field="tehsil",
                        title="Inconsistent Village–Tehsil Mapping",
                        explanation=(
                            f"Village '{record_data.get('village_name')}' appears under Tehsil '{other.tehsil}' in Record #{other.id}, "
                            f"differing from '{record_data.get('tehsil')}'."
                        ),
                    )
                    break

    # 9. Inconsistent information between uploaded document (OCR) and entered record
    if ocr_snapshot:
        key_compare_fields = [
            ("owner_name", "Owner Name"),
            ("khasra_number", "Khasra Number"),
            ("village_name", "Village Name"),
            ("district", "District"),
            ("land_area", "Land Area"),
            ("document_registration_number", "Document Registration Number"),
        ]
        for field, label in key_compare_fields:
            ocr_val = str(ocr_snapshot.get(field) or "").strip()
            entered_val = str(record_data.get(field) or "").strip()
            if _is_missing(ocr_val) or _is_missing(entered_val):
                continue
            ratio = SequenceMatcher(None, _norm(ocr_val), _norm(entered_val)).ratio()
            if ratio < 0.72:
                _add_issue(
                    issues,
                    code=f"OCR_MISMATCH_{field.upper()}",
                    severity="warning",
                    field=field,
                    title=f"Document vs. Entered Record Mismatch ({label})",
                    explanation=(
                        f"Entered {label} ('{entered_val}') differs from the original OCR extraction ('{ocr_val}'). "
                        "Original ownership data is preserved in audit history; manual verification is required."
                    ),
                )

    if raw_ocr_text:
        raw_lower = _norm(raw_ocr_text)
        for field, label in [
            ("khasra_number", "Khasra Number"),
            ("document_registration_number", "Document Registration Number"),
        ]:
            entered_val = str(record_data.get(field) or "").strip()
            if not _is_missing(entered_val) and len(_norm_code(entered_val)) >= 3:
                # Check if entered value appears in raw OCR text (allowing minor spacing/punctuation differences)
                if _norm(entered_val) not in raw_lower and _norm_code(entered_val) not in _norm_code(raw_ocr_text):
                    # Avoid duplicate issue if OCR_MISMATCH already fired for same field
                    if not any(i["field"] == field and i["code"].startswith("OCR_MISMATCH_") for i in issues):
                        _add_issue(
                            issues,
                            code=f"NOT_IN_DOCUMENT_{field.upper()}",
                            severity="warning",
                            field=field,
                            title=f"{label} Not Found in Uploaded Document Text",
                            explanation=(
                                f"Entered {label} ('{entered_val}') was not found inside the extracted text of the uploaded document. "
                                "Confirm this correction against the scanned image."
                            ),
                        )

    error_count = sum(1 for i in issues if i["severity"] == "error")
    warning_count = sum(1 for i in issues if i["severity"] == "warning")

    if error_count > 0:
        status = "error"
    elif warning_count > 0:
        status = "needs_review"
    else:
        status = "valid"

    score = max(0, 100 - (error_count * 22) - (warning_count * 8))

    return {
        "validation_status": status,
        "validation_score": score,
        "issues": issues,
    }
