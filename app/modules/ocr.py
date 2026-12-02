
"""M2 OCR: page images -> words, bounding boxes and confidence."""

import numpy as np

from .. import config


def _tesseract(img: np.ndarray) -> list[dict]:
    import pytesseract

    data = pytesseract.image_to_data(
        img,
        output_type=pytesseract.Output.DICT,
        config="--psm 6",
    )

    words = []

    for i, text in enumerate(data["text"]):
        text = text.strip()
        conf = float(data["conf"][i])

        if not text or conf < 0:
            continue

        x = data["left"][i]
        y = data["top"][i]
        w = data["width"][i]
        h = data["height"][i]

        words.append({
            "text": text,
            "bbox": [x, y, x + w, y + h],
            "conf": round(conf / 100, 3),
        })

    return words


def _paddle(img: np.ndarray) -> list[dict]:
    from paddleocr import PaddleOCR

    global _PADDLE

    if "_PADDLE" not in globals():
        _PADDLE = PaddleOCR(use_angle_cls=True, lang="en")

    result = _PADDLE.ocr(img, cls=True)
    words = []

    for line in (result[0] or []):
        pts, (text, conf) = line

        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]

        x1, y1 = min(xs), min(ys)
        x2, y2 = max(xs), max(ys)

        tokens = text.split()

        if not tokens:
            continue

        step = (x2 - x1) / len(text)
        pos = 0

        for token in tokens:
            start = text.index(token, pos)
            pos = start + len(token)

            words.append({
                "text": token,
                "bbox": [
                    int(x1 + start * step),
                    int(y1),
                    int(x1 + pos * step),
                    int(y2),
                ],
                "conf": round(float(conf), 3),
            })

    return words


def run_ocr(
    pages: list,
    invoice_id: str,
    image_path: str,
    engine: str | None = None,
) -> dict:
    """OCR all pages; later pages are stacked below earlier ones."""

    engine = engine or config.OCR_ENGINE
    fn = _paddle if engine == "paddle" else _tesseract

    words, y_off, width = [], 0, 0

    for page in pages:
        img = page.original if hasattr(page, "original") else page

        for word in fn(img):
            x1, y1, x2, y2 = word["bbox"]
            word["bbox"] = [x1, y1 + y_off, x2, y2 + y_off]
            words.append(word)

        y_off += img.shape[0]
        width = max(width, img.shape[1])

    return {
        "invoice_id": invoice_id,
        "image_path": image_path,
        "width": width,
        "height": y_off,
        "engine": engine,
        "words": words,
    }


def group_lines(words: list[dict]) -> list[list[dict]]:
    """Group words into reading-order lines using their vertical centres."""

    if not words:
        return []

    heights = sorted(
        word["bbox"][3] - word["bbox"][1]
        for word in words
    )

    tol = max(4, heights[len(heights) // 2] * 0.6)

    sorted_words = sorted(
        words,
        key=lambda word: (word["bbox"][1] + word["bbox"][3]) / 2,
    )

    lines, current, current_y = [], [], None

    for word in sorted_words:
        cy = (word["bbox"][1] + word["bbox"][3]) / 2

        if current and abs(cy - current_y) > tol:
            lines.append(sorted(current, key=lambda item: item["bbox"][0]))
            current = []

        current.append(word)

        current_y = sum(
            (item["bbox"][1] + item["bbox"][3]) / 2
            for item in current
        ) / len(current)

    if current:
        lines.append(sorted(current, key=lambda item: item["bbox"][0]))

    return lines


def ocr_text(ocr: dict) -> str:
    return "\n".join(
        " ".join(word["text"] for word in line)
        for line in group_lines(ocr["words"])
    )
