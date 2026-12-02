"""M1 Preprocessing: file -> clean page images (original kept for the dashboard)."""
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

MAX_SIDE = 2400
PDF_DPI = 250


@dataclass
class Page:
    original: np.ndarray  # BGR, resized, what the reviewer sees
    clean: np.ndarray     # grayscale, denoised, deskewed, what OCR reads


def _resize(img: np.ndarray) -> np.ndarray:
    h, w = img.shape[:2]
    scale = MAX_SIDE / max(h, w)
    if scale < 1:
        img = cv2.resize(img, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    return img


def _deskew(gray: np.ndarray) -> tuple[np.ndarray, np.ndarray | None, float]:
    """Rotate so text lines are horizontal. Returns (gray, rotation matrix, angle)."""
    inv = cv2.bitwise_not(gray)
    _, bw = cv2.threshold(inv, 0, 255, cv2.THRESH_BINARY | cv2.THRESH_OTSU)
    coords = np.column_stack(np.where(bw > 0))
    if len(coords) < 200:
        return gray, None, 0.0
    angle = cv2.minAreaRect(coords[:, ::-1].astype(np.float32))[-1]
    angle = angle - 90 if angle > 45 else angle  # normalise to (-45, 45]
    if abs(angle) < 0.3 or abs(angle) > 15:      # tiny or implausible: leave it
        return gray, None, 0.0
    h, w = gray.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    out = cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return out, m, angle


def process_image(img_bgr: np.ndarray) -> Page:
    original = _resize(img_bgr)
    gray = cv2.cvtColor(original, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)
    gray, m, _ = _deskew(gray)
    if m is not None:  # keep the reviewer image straight too
        h, w = original.shape[:2]
        original = cv2.warpAffine(original, m, (w, h), flags=cv2.INTER_CUBIC,
                                  borderMode=cv2.BORDER_REPLICATE)
    return Page(original=original, clean=gray)


def load_pages(path: str | Path) -> list[Page]:
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        import pymupdf
        pages = []
        with pymupdf.open(path) as doc:
            for p in doc:
                pix = p.get_pixmap(dpi=PDF_DPI, colorspace=pymupdf.csRGB)
                arr = np.frombuffer(pix.samples, np.uint8).reshape(pix.height, pix.width, 3)
                pages.append(process_image(cv2.cvtColor(arr, cv2.COLOR_RGB2BGR)))
        if not pages:
            raise ValueError("PDF has no pages")
        return pages
    img = cv2.imread(str(path), cv2.IMREAD_COLOR)
    if img is None:
        raise ValueError(f"Cannot read image: {path.name}")
    return [process_image(img)]
