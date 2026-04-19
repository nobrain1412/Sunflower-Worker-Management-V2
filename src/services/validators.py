from __future__ import annotations

import re
from datetime import datetime


def normalize_spaces(value: str) -> str:
    return re.sub(r"\s+", " ", value or "").strip()


def is_valid_id_number(value: str) -> bool:
    return bool(re.fullmatch(r"\d{12}", (value or "").strip()))


def parse_date_text(value: str) -> str | None:
    text = (value or "").strip()
    if not text:
        return None

    for fmt in ("%d/%m/%Y", "%Y-%m-%d"):
        try:
            return datetime.strptime(text, fmt).strftime("%Y-%m-%d")
        except ValueError:
            continue
    return None


def parse_amount_text(value: str) -> float | None:
    text = (value or "").strip().replace(",", "")
    if not text:
        return None
    try:
        amount = float(text)
    except ValueError:
        return None
    return amount if amount >= 0 else None
