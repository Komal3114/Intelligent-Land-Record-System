import re

NOT_DETECTED = "Not Detected"

FIELD_LABELS = {
    "owner_name": [
        r"owner(?:'s)?\s*name",
        r"name\s*of\s*(?:the\s*)?owner",
        r"land\s*holder(?:'s)?\s*name",
        r"khatedar(?:'s)?\s*name",
        r"pattadar(?:'s)?\s*name",
        r"bhumiswami(?:\s*name)?",
        r"recorded\s*owner",
    ],
    "father_husband_name": [
        r"father(?:'s)?\s*/\s*husband(?:'s)?\s*name",
        r"father\s*or\s*husband(?:'s)?\s*name",
        r"father(?:'s)?\s*name",
        r"husband(?:'s)?\s*name",
        r"guardian(?:'s)?\s*name",
        r"son\s*/\s*wife\s*/\s*daughter\s*of",
    ],
    "khasra_number": [
        r"khasra\s*(?:no\.?|number)",
        r"gata\s*(?:no\.?|number|sankhya)",
        r"khasra",
    ],
    "khata_number": [
        r"khata(?:uni)?\s*(?:no\.?|number)",
        r"khata\s*id",
    ],
    "plot_number": [
        r"plot\s*(?:no\.?|number)",
        r"chak\s*(?:no\.?|number)",
        r"parcel\s*(?:no\.?|number)",
    ],
    "village_name": [
        r"village\s*name",
        r"revenue\s*village",
        r"village\s*/\s*mouza",
        r"mouza",
        r"village",
        r"gram",
    ],
    "tehsil": [
        r"tehsil\s*/\s*taluka",
        r"tehsil",
        r"taluka",
        r"taluk",
        r"sub[\s\-]*division",
        r"mandal",
    ],
    "district": [
        r"district\s*name",
        r"district",
        r"distt\.?",
        r"zila",
    ],
    "state": [
        r"state\s*name",
        r"state",
    ],
    "land_area": [
        r"land\s*area",
        r"total\s*area",
        r"measured\s*area",
        r"area\s*\(.*?\)",
        r"rakba",
        r"area",
    ],
    "land_type": [
        r"land\s*type",
        r"type\s*of\s*land",
        r"land\s*classification",
        r"classification",
        r"nature\s*of\s*land",
        r"land\s*category",
        r"kism",
    ],
    "survey_number": [
        r"revenue\s*survey\s*(?:no\.?|number)",
        r"survey\s*(?:no\.?|number)",
        r"sy\.?\s*no\.?",
    ],
    "document_registration_number": [
        r"document\s*registration\s*(?:no\.?|number)",
        r"registration\s*(?:no\.?|number)",
        r"reg(?:n)?\.?\s*(?:no\.?|number)",
        r"deed\s*(?:no\.?|number)",
        r"document\s*(?:no\.?|number)",
    ],
}

ALL_LABEL_PATTERNS = [pat for patterns in FIELD_LABELS.values() for pat in patterns]
ANY_LABEL_RE = re.compile(
    r"^(?:" + "|".join(ALL_LABEL_PATTERNS) + r")\s*[:\-–=]*\s*(?:$|\S)",
    re.IGNORECASE,
)
LABEL_ONLY_RE = re.compile(
    r"^(?:" + "|".join(ALL_LABEL_PATTERNS) + r")\s*[:\-–=]?\s*$",
    re.IGNORECASE,
)

PLACEHOLDER_VALUES = {
    "",
    "-",
    "--",
    "n/a",
    "na",
    "nil",
    "none",
    "null",
    "not detected",
    "not available",
    "unknown",
    ".",
}

LAND_TYPE_KEYWORDS = [
    "Agricultural",
    "Residential",
    "Commercial",
    "Industrial",
    "Irrigated",
    "Non-Agricultural",
    "Barren",
    "Forest",
    "Wetland",
    "Dry Land",
    "Pasture",
    "Orchard",
]


def _clean_value(val: str) -> str:
    if not val:
        return NOT_DETECTED
    cleaned = re.sub(r"\s+", " ", val).strip(" \t\r\n:;-–|•")
    if cleaned.lower() in PLACEHOLDER_VALUES:
        return NOT_DETECTED
    if LABEL_ONLY_RE.match(cleaned):
        return NOT_DETECTED
    # Strip trailing inline next-label if OCR joined two columns on one line
    split_match = re.search(
        r"\s{2,}(?:" + "|".join(ALL_LABEL_PATTERNS) + r")\s*[:\-–=]",
        cleaned,
        re.IGNORECASE,
    )
    if split_match:
        cleaned = cleaned[: split_match.start()].strip(" \t\r\n:;-–|")
    if not cleaned or cleaned.lower() in PLACEHOLDER_VALUES:
        return NOT_DETECTED
    return cleaned


def _extract_by_labels(lines: list[str], label_patterns: list[str]) -> str:
    combined_pat = r"(?:" + "|".join(label_patterns) + r")"
    # Match "Label : Value" or "Label - Value" or "Label Value" (when separated clearly)
    same_line_re = re.compile(
        r"^\s*(?:[\d]+\.\s*)?" + combined_pat + r"\s*[:\-–=;\.]\s*(.+)$",
        re.IGNORECASE,
    )
    # Match when OCR drops the colon, e.g. "Khasra Number 142/2"
    no_colon_re = re.compile(
        r"^\s*(?:[\d]+\.\s*)?" + combined_pat + r"\s{1,4}(.+)$",
        re.IGNORECASE,
    )
    label_header_re = re.compile(
        r"^\s*(?:[\d]+\.\s*)?" + combined_pat + r"\s*[:\-–=;\.]?\s*$",
        re.IGNORECASE,
    )

    for idx, line in enumerate(lines):
        m = same_line_re.match(line)
        if m:
            candidate = _clean_value(m.group(1))
            if candidate != NOT_DETECTED:
                return candidate

    for idx, line in enumerate(lines):
        if label_header_re.match(line):
            # Look ahead 1 line for table/stacked OCR layout
            if idx + 1 < len(lines):
                next_line = lines[idx + 1].strip()
                if next_line and not LABEL_ONLY_RE.match(next_line) and not ANY_LABEL_RE.match(next_line):
                    candidate = _clean_value(next_line)
                    if candidate != NOT_DETECTED:
                        return candidate

    for idx, line in enumerate(lines):
        m = no_colon_re.match(line)
        if m:
            candidate = _clean_value(m.group(1))
            if candidate != NOT_DETECTED:
                return candidate

    return NOT_DETECTED


def parse_land_area(area_str: str):
    """Returns (numeric_float_or_none, unit_str_or_none) from a land area string."""
    if not area_str or area_str == NOT_DETECTED:
        return None, None
    m = re.search(
        r"(-?\d+(?:\.\d+)?)\s*(hectares?|ha|acres?|bigha|biswa|sq\.?\s*ft\.?|sq\.?\s*m\.?|sqm|sqft|gunta|cents?|kanal|marla)?",
        area_str,
        re.IGNORECASE,
    )
    if not m:
        return None, None
    try:
        val = float(m.group(1))
    except ValueError:
        return None, None
    unit = m.group(2).strip() if m.group(2) else None
    return val, unit


def extract_structured_fields(raw_text: str) -> dict:
    """
    Extracts all 13 standard land-record fields from OCR/PDF text.
    Never fabricates values; returns 'Not Detected' whenever unavailable.
    """
    result = {field: NOT_DETECTED for field in FIELD_LABELS}
    if not raw_text or not raw_text.strip():
        return result

    lines = [line.strip() for line in raw_text.splitlines() if line.strip()]

    for field, patterns in FIELD_LABELS.items():
        result[field] = _extract_by_labels(lines, patterns)

    # Secondary regex / NLP heuristics ONLY when direct label extraction returned Not Detected
    # 1. Father/Husband via S/O, W/O, D/O shorthand inside text
    if result["father_husband_name"] == NOT_DETECTED:
        rel_match = re.search(
            r"\b(?:S/O|W/O|D/O|Son\s+of|Wife\s+of|Daughter\s+of)\s*[:\.\-]?\s*([A-Za-z][A-Za-z\s\.]{2,50}?)(?:,|\n|$)",
            raw_text,
            re.IGNORECASE,
        )
        if rel_match:
            candidate = _clean_value(rel_match.group(1))
            if candidate != NOT_DETECTED:
                result["father_husband_name"] = candidate

    # 2. Land Area fallback: look for explicit area measurement with units if unlabeled
    if result["land_area"] == NOT_DETECTED:
        area_match = re.search(
            r"\b(\d+(?:\.\d+)?\s*(?:Hectares?|Ha|Acres?|Bigha|Sq\.?\s*Ft\.?|Sq\.?\s*M\.?|Kanal|Marla))\b",
            raw_text,
            re.IGNORECASE,
        )
        if area_match:
            result["land_area"] = _clean_value(area_match.group(1))

    # 3. Land Type keyword fallback if still Not Detected
    if result["land_type"] == NOT_DETECTED:
        for kw in LAND_TYPE_KEYWORDS:
            if re.search(r"\b" + re.escape(kw) + r"\b", raw_text, re.IGNORECASE):
                result["land_type"] = kw
                break

    return result
