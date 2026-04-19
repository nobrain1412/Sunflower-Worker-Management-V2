from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

import numpy as np

from src.config import settings

try:
    import easyocr
except Exception:  # pragma: no cover
    easyocr = None

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


@dataclass
class OCRResult:
    fields: dict[str, Any]
    raw_lines: list[str]
    confidence: float


class CCCDOCRService:
    def __init__(self) -> None:
        self.enabled = settings.ocr_enabled and easyocr is not None and cv2 is not None
        self.reader = None

    def _ensure_reader(self) -> None:
        if not self.enabled:
            return
        if self.reader is None:
            self.reader = easyocr.Reader(list(settings.ocr_langs), gpu=False)

    @staticmethod
    def _preprocess(image_bytes: bytes) -> np.ndarray:
        if cv2 is None:
            raise RuntimeError("OpenCV is not available in this environment.")
        arr = np.frombuffer(image_bytes, dtype=np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is None:
            raise ValueError("Invalid image format.")
        gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
        denoised = cv2.fastNlMeansDenoising(gray, h=10)
        return cv2.equalizeHist(denoised)

    @staticmethod
    def _normalize_text(value: str) -> str:
        no_accents = "".join(
            ch for ch in unicodedata.normalize("NFD", value.lower()) if unicodedata.category(ch) != "Mn"
        )
        return re.sub(r"\s+", " ", no_accents).strip()

    @staticmethod
    def _pick_next_value(lines: list[str], index: int) -> str:
        if index + 1 < len(lines):
            return lines[index + 1].strip()
        return ""

    @staticmethod
    def _extract_fields(lines: list[str]) -> dict[str, str]:
        joined = " ".join(lines)
        id_match = re.search(r"\b\d{12}\b", joined)
        dob_match = re.search(r"\b(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})\b", joined)

        full_name = ""
        address = ""
        birth_from_label = ""
        for idx, line in enumerate(lines):
            normalized = CCCDOCRService._normalize_text(line)

            if "ho va ten" in normalized:
                if ":" in line:
                    full_name = line.split(":", 1)[1].strip()
                if not full_name:
                    full_name = CCCDOCRService._pick_next_value(lines, idx)

            if "noi thuong tru" in normalized:
                if ":" in line:
                    address = line.split(":", 1)[1].strip()
                if not address:
                    address = CCCDOCRService._pick_next_value(lines, idx)

            if "ngay sinh" in normalized:
                inline = re.search(r"(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", line)
                if inline:
                    birth_from_label = inline.group(1)
                elif idx + 1 < len(lines):
                    next_line = lines[idx + 1]
                    next_inline = re.search(r"(\d{2}/\d{2}/\d{4}|\d{4}-\d{2}-\d{2})", next_line)
                    if next_inline:
                        birth_from_label = next_inline.group(1)

        if not full_name:
            name_candidates = [x.strip() for x in lines if x.isupper() and len(x.strip()) >= 6]
            full_name = name_candidates[0] if name_candidates else ""

        return {
            "id_number": id_match.group(0) if id_match else "",
            "dob": birth_from_label or (dob_match.group(0) if dob_match else ""),
            "full_name": full_name,
            "address": address,
        }

    def extract_from_image(self, image_bytes: bytes) -> OCRResult:
        if not self.enabled:
            return OCRResult(fields={}, raw_lines=[], confidence=0.0)

        self._ensure_reader()
        processed = self._preprocess(image_bytes)
        detections = self.reader.readtext(processed)
        lines = [item[1].strip() for item in detections if item[1].strip()]
        confidence = sum(item[2] for item in detections) / len(detections) if detections else 0.0
        fields = self._extract_fields(lines)
        return OCRResult(fields=fields, raw_lines=lines, confidence=round(confidence, 4))
