from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.recon_engine.utils import to_float

CASES = [
    # US
    ("$1,234.56", 1234.56),
    ("1,234", 1234.0),
    ("1,234,567.89", 1234567.89),
    ("-1,234.50", -1234.5),
    (".50", 0.5),
    # European
    ("€1.234,56", 1234.56),
    ("1.234.567,89 EUR", 1234567.89),
    ("1 234,56", 1234.56),
    ("1.234.567", 1234567.0),
    ("12,50", 12.5),
    ("0,125", 0.125),
    ("-1.234,50", -1234.5),
    # Indian grouping
    ("12,34,567.89 INR", 1234567.89),
    # OCR damage
    ("$1,25O.0O", 1250.0),
    ("€1.2S4,5O", 1254.5),
    # Ambiguous: a lone dot is always the decimal point
    ("1.234", 1.234),
    # Already numeric
    (1234.56, 1234.56),
    # Not numbers
    ("1.2.3", None),
    ("1,2.3,4", None),
    ("n/a", None),
    ("", None),
    (None, None),
]


def test_to_float() -> None:
    for raw, expected in CASES:
        got = to_float(raw)
        assert got == expected, f"to_float({raw!r}) = {got!r}, expected {expected!r}"


if __name__ == "__main__":
    test_to_float()
    print(f"{len(CASES)} number formats passed.")
