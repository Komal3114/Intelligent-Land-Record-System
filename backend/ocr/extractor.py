import os
import shutil
import cv2
import pymupdf as fitz
import numpy as np
import pytesseract

from .preprocessor import preprocess_image_array
from .parser import extract_structured_fields

_easyocr_reader = None
OCR_MODEL_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "models")


def _get_easyocr_reader():
    global _easyocr_reader
    if _easyocr_reader is None:
        import easyocr

        os.makedirs(OCR_MODEL_DIR, exist_ok=True)
        has_cached = (
            os.path.exists(os.path.join(OCR_MODEL_DIR, "craft_mlt_25k.pth"))
            and os.path.exists(os.path.join(OCR_MODEL_DIR, "english_g2.pth"))
        )
        _easyocr_reader = easyocr.Reader(
            ["en"],
            gpu=False,
            verbose=False,
            model_storage_directory=OCR_MODEL_DIR,
            download_enabled=not has_cached,
        )
    return _easyocr_reader


def _is_tesseract_available() -> bool:
    if shutil.which("tesseract"):
        return True
    default_win = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
    if os.path.exists(default_win):
        pytesseract.pytesseract.tesseract_cmd = default_win
        return True
    return False


def _run_easyocr_on_rgb(rgb_image: np.ndarray):
    reader = _get_easyocr_reader()
    detections = reader.readtext(rgb_image, detail=1, paragraph=False)
    if not detections:
        return "", 0.0

    # Group detections by approximate Y coordinate so multi-column rows stay ordered on the same line
    sorted_dets = sorted(detections, key=lambda d: (round(d[0][0][1] / 18), d[0][0][0]))
    lines = []
    current_row_y = None
    current_row_items = []
    confidences = []

    for bbox, text, conf in sorted_dets:
        text = text.strip()
        if not text:
            continue
        confidences.append(float(conf))
        y_top = bbox[0][1]
        if current_row_y is None or abs(y_top - current_row_y) <= 18:
            if current_row_y is None:
                current_row_y = y_top
            current_row_items.append((bbox[0][0], text))
        else:
            current_row_items.sort(key=lambda item: item[0])
            lines.append(" ".join(item[1] for item in current_row_items))
            current_row_y = y_top
            current_row_items = [(bbox[0][0], text)]

    if current_row_items:
        current_row_items.sort(key=lambda item: item[0])
        lines.append(" ".join(item[1] for item in current_row_items))

    avg_conf = round((sum(confidences) / len(confidences)) * 100.0, 2) if confidences else 0.0
    return "\n".join(lines), avg_conf


def _run_tesseract_on_binary(binary_image: np.ndarray):
    data = pytesseract.image_to_data(binary_image, output_type=pytesseract.Output.DICT)
    text = pytesseract.image_to_string(binary_image, config="--psm 6")
    confs = [float(c) for c in data.get("conf", []) if str(c).lstrip("-").isdigit() and float(c) >= 0]
    avg_conf = round(sum(confs) / len(confs), 2) if confs else 0.0
    return text.strip(), avg_conf


def _run_image_ocr(image_bgr: np.ndarray, engine_pref: str = "auto"):
    rgb_clean, binary, pre_meta = preprocess_image_array(image_bgr)

    use_tesseract = engine_pref == "tesseract" and _is_tesseract_available()
    if engine_pref == "tesseract" and not _is_tesseract_available():
        # Fall back gracefully to EasyOCR if Tesseract binary is not installed
        use_tesseract = False

    if use_tesseract:
        text, conf = _run_tesseract_on_binary(binary)
        engine_used = "Tesseract OCR + OpenCV"
    else:
        text, conf = _run_easyocr_on_rgb(rgb_clean)
        engine_used = "EasyOCR + OpenCV"

    return text, conf, engine_used, pre_meta


def process_document_ocr(file_path: str, preview_output_path: str = None, engine_pref: str = "auto") -> dict:
    """
    Processes PDF, JPG, JPEG, or PNG land documents.
    - For PDFs: Uses PyMuPDF to extract embedded text AND renders first page preview;
      if PDF pages are scanned images (little/no text), rasterizes at 300 DPI and runs OpenCV + OCR.
    - For Images: Runs OpenCV preprocessing + EasyOCR/Tesseract.
    Returns structured dict with raw_text, extracted_fields, confidence, engine_used, preview_path, preprocessing_info.
    """
    if not os.path.exists(file_path):
        raise FileNotFoundError(f"Uploaded document not found on disk: {file_path}")

    ext = os.path.splitext(file_path)[1].lower().lstrip(".")
    raw_text_parts = []
    confidences = []
    engine_used = "Unknown"
    pre_meta = {}
    generated_preview = None

    if ext == "pdf":
        doc = fitz.open(file_path)
        if doc.page_count == 0:
            doc.close()
            raise ValueError("Uploaded PDF contains zero pages.")

        # Render page 1 preview PNG for browser comparison
        if preview_output_path:
            pix_preview = doc[0].get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
            pix_preview.save(preview_output_path)
            generated_preview = preview_output_path

        embedded_texts = []
        for page in doc:
            txt = (page.get_text("text") or "").strip()
            if txt:
                embedded_texts.append(txt)

        combined_embedded = "\n".join(embedded_texts).strip()
        alnum_count = sum(1 for ch in combined_embedded if ch.isalnum())

        if alnum_count >= 40:
            raw_text_parts.append(combined_embedded)
            engine_used = "PyMuPDF (Digital PDF Text)"
            confidences.append(99.0)
            pre_meta = {
                "page_count": doc.page_count,
                "mode": "embedded_text_extraction",
            }
        else:
            # Scanned PDF -> render each page up to 5 pages at 300 DPI and run OpenCV + OCR
            max_pages = min(doc.page_count, 5)
            for idx in range(max_pages):
                page = doc[idx]
                pix = page.get_pixmap(matrix=fitz.Matrix(300 / 72, 300 / 72), alpha=False)
                img_array = np.frombuffer(pix.samples, dtype=np.uint8).reshape(pix.height, pix.width, pix.n)
                if pix.n == 3:
                    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                else:
                    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGBA2BGR)
                page_text, page_conf, eng, meta = _run_image_ocr(img_bgr, engine_pref=engine_pref)
                if page_text:
                    raw_text_parts.append(page_text)
                confidences.append(page_conf)
                engine_used = f"PyMuPDF + {eng}"
                pre_meta = {**meta, "page_count": doc.page_count, "ocr_pages_processed": max_pages}
        doc.close()

    elif ext in {"jpg", "jpeg", "png"}:
        img_bgr = cv2.imread(file_path)
        if img_bgr is None:
            raise ValueError("Unable to decode uploaded image. The file may be corrupted or not a valid image.")
        if preview_output_path:
            cv2.imwrite(preview_output_path, img_bgr)
            generated_preview = preview_output_path
        text, conf, eng, meta = _run_image_ocr(img_bgr, engine_pref=engine_pref)
        if text:
            raw_text_parts.append(text)
        confidences.append(conf)
        engine_used = eng
        pre_meta = meta
    else:
        raise ValueError(f"Unsupported file format: .{ext}")

    raw_text = "\n".join(raw_text_parts).strip()
    if not raw_text:
        raise RuntimeError(
            "OCR completed but could not detect readable text in the document. "
            "Please ensure the scan is clear, well-lit, and contains legible land record text."
        )

    extracted_fields = extract_structured_fields(raw_text)
    avg_confidence = round(sum(confidences) / len(confidences), 2) if confidences else 0.0

    return {
        "raw_text": raw_text,
        "extracted_fields": extracted_fields,
        "confidence": avg_confidence,
        "engine_used": engine_used,
        "preview_path": generated_preview,
        "preprocessing_info": pre_meta,
    }
