import cv2
import numpy as np


def _deskew(binary_img: np.ndarray, source_img: np.ndarray):
    coords = np.column_stack(np.where(binary_img > 0))
    if len(coords) < 50:
        return source_img, 0.0
    angle = cv2.minAreaRect(coords)[-1]
    if angle < -45:
        angle = -(90 + angle)
    else:
        angle = -angle
    # Only apply deskew for noticeable small tilts (avoid 90-deg flips on noisy borders)
    if abs(angle) < 0.4 or abs(angle) > 15.0:
        return source_img, 0.0
    (h, w) = source_img.shape[:2]
    center = (w // 2, h // 2)
    M = cv2.getRotationMatrix2D(center, angle, 1.0)
    rotated = cv2.warpAffine(
        source_img,
        M,
        (w, h),
        flags=cv2.INTER_CUBIC,
        borderMode=cv2.BORDER_REPLICATE,
    )
    return rotated, round(float(angle), 2)


def preprocess_image_array(image: np.ndarray):
    """
    Applies OpenCV preprocessing pipeline for scanned land records:
    1. Upscale low-resolution scans so text height is sufficient for OCR
    2. Convert to grayscale
    3. CLAHE contrast normalization
    4. Non-local means denoising
    5. Deskew correction
    6. Adaptive binary image for Tesseract / clean RGB for EasyOCR
    """
    if image is None or image.size == 0:
        raise ValueError("Empty or unreadable image buffer provided to OpenCV preprocessor.")

    orig_h, orig_w = image.shape[:2]
    scale_factor = 1.0
    if orig_w < 1200:
        scale_factor = round(min(2.2, 1400.0 / max(orig_w, 1)), 2)
        image = cv2.resize(
            image,
            (int(orig_w * scale_factor), int(orig_h * scale_factor)),
            interpolation=cv2.INTER_CUBIC,
        )

    if len(image.shape) == 3:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    else:
        gray = image.copy()

    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    enhanced = clahe.apply(gray)
    denoised = cv2.fastNlMeansDenoising(enhanced, None, h=10, templateWindowSize=7, searchWindowSize=21)

    _, thresh_inv = cv2.threshold(denoised, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
    deskewed_gray, skew_angle = _deskew(thresh_inv, denoised)

    # Adaptive thresholded version (useful for Tesseract)
    binary = cv2.adaptiveThreshold(
        deskewed_gray,
        255,
        cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
        cv2.THRESH_BINARY,
        31,
        11,
    )

    # Clean 3-channel RGB image for EasyOCR
    rgb_clean = cv2.cvtColor(deskewed_gray, cv2.COLOR_GRAY2RGB)

    metadata = {
        "original_dimensions": f"{orig_w}x{orig_h}",
        "processed_dimensions": f"{deskewed_gray.shape[1]}x{deskewed_gray.shape[0]}",
        "upscale_factor": scale_factor,
        "deskew_angle_deg": skew_angle,
        "pipeline": ["resize_if_low_res", "grayscale", "clahe_contrast", "nlm_denoise", "deskew", "adaptive_threshold"],
    }
    return rgb_clean, binary, metadata


def preprocess_image_file(image_path: str):
    image = cv2.imread(image_path)
    if image is None:
        raise ValueError(f"OpenCV could not decode image file: {image_path}")
    return preprocess_image_array(image)
