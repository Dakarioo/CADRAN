"""Barcodes (EAN, UPC, GTIN). A code that fails its own check digit is dropped, never repaired."""

import re


def valid_gtin(text: str | None) -> str | None:
    """The code on thirteen or fourteen digits, or ``None`` when it is absent or wrong."""
    digits = re.sub(r"\D", "", text or "")
    if len(digits) not in (8, 12, 13, 14) or not digits.strip("0"):
        return None
    total = sum(int(digit) * (3 if rank % 2 == 0 else 1) for rank, digit in enumerate(reversed(digits[:-1])))
    return digits.zfill(13) if (10 - total % 10) % 10 == int(digits[-1]) else None
