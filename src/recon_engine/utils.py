from __future__ import annotations

import datetime as dt
import re
from typing import Any


DATE_FORMATS = [
    "%Y-%m-%d",
    "%m/%d/%Y",
    "%m-%d-%Y",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%Y/%m/%d",
]

OCR_CHAR_MAP = str.maketrans(
    {
        "O": "0",
        "o": "0",
        "I": "1",
        "l": "1",
        "|": "1",
        "S": "5",
        "B": "8",
    }
)


def clean_string(value: Any) -> str:
    if value is None:
        return ""
    text = str(value).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def normalize_email(value: Any) -> str:
    return clean_string(value).lower()


def normalize_phone(value: Any) -> str:
    raw = clean_string(value).translate(OCR_CHAR_MAP)
    digits = re.sub(r"\D+", "", raw)
    if len(digits) == 11 and digits.startswith("1"):
        return digits[1:]
    return digits


def parse_date(value: Any) -> str:
    raw = clean_string(value)
    if not raw:
        return ""
    for fmt in DATE_FORMATS:
        try:
            return dt.datetime.strptime(raw, fmt).date().isoformat()
        except ValueError:
            continue
    return raw


def to_float(value: Any) -> float | None:
    """Parse a money string without knowing which locale it came from.

    - Both separators present: the last one is the decimal point, so
      "1,234.56" and "1.234,56" are both 1234.56.
    - One comma: thousands if exactly three digits follow it ("1,234"),
      otherwise decimal ("12,50", "0,125").
    - One dot: always decimal. "1.234" is ambiguous and is read as 1.234.
    - The same separator repeated: thousands ("1,234,567", "1.234.567").

    Returns None when the string isn't a number.
    """
    raw = clean_string(value)
    if not raw:
        return None
    raw = raw.replace(" ", "")
    raw = re.sub(r"(?i)(usd|eur|gbp|cad|aud|inr|jpy)", "", raw)
    raw = raw.translate(OCR_CHAR_MAP)
    raw = re.sub(r"[^0-9.,\-]", "", raw)

    if "," in raw and "." in raw:
        decimal = "," if raw.rfind(",") > raw.rfind(".") else "."
        if raw.count(decimal) > 1:
            return None
        raw = raw.replace("." if decimal == "," else ",", "").replace(decimal, ".")
    elif raw.count(",") == 1:
        left, right = raw.split(",")
        thousands = len(right) == 3 and left.lstrip("-") not in ("", "0")
        raw = left + right if thousands else f"{left}.{right}"
    elif "," in raw:
        raw = raw.replace(",", "")
    elif raw.count(".") > 1:
        if not re.fullmatch(r"-?\d{1,3}(\.\d{3})+", raw):
            return None
        raw = raw.replace(".", "")

    try:
        return float(raw)
    except ValueError:
        return None


def detect_currency(value: Any, default: str = "USD") -> str:
    raw = clean_string(value)
    if not raw:
        return default
    upper = raw.upper()
    if "EUR" in upper or "€" in raw:
        return "EUR"
    if "GBP" in upper or "£" in raw:
        return "GBP"
    if "CAD" in upper:
        return "CAD"
    if "AUD" in upper:
        return "AUD"
    if "INR" in upper or "₹" in raw:
        return "INR"
    if "JPY" in upper or "¥" in raw:
        return "JPY"
    return "USD" if ("$" in raw or "USD" in upper) else default
