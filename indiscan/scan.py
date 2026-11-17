"""Barcode helpers: validate GTIN/EAN codes and decode them from a photo.

`is_valid_gtin` and `is_indian_gtin` are pure. `decode_barcodes` needs the
optional `pyzbar` package plus the system zbar library (libzbar0); it raises
RuntimeError with an install hint if they are missing.
"""
from __future__ import annotations

# GS1 India's company prefix: barcodes starting 890 were registered in India.
INDIA_PREFIX = "890"
_RETAIL_TYPES = {"EAN13", "EAN8", "UPCA"}


def is_valid_gtin(code: str) -> bool:
    """Check the GS1 mod-10 check digit of an EAN-8/UPC-A/EAN-13/GTIN-14 code."""
    code = (code or "").strip()
    if not code.isdigit() or len(code) not in (8, 12, 13, 14):
        return False
    body, check = code[:-1], int(code[-1])
    # Weights alternate 3,1,3,... starting from the digit next to the check digit.
    total = sum(int(d) * (3 if i % 2 == 0 else 1) for i, d in enumerate(reversed(body)))
    return (10 - total % 10) % 10 == check


def is_indian_gtin(code: str) -> bool:
    """True for a valid EAN-13 whose GS1 prefix is India's (890)."""
    code = (code or "").strip()
    return len(code) == 13 and code.startswith(INDIA_PREFIX) and is_valid_gtin(code)


def decode_barcodes(image) -> list[str]:
    """Return the valid retail barcodes (EAN-13, EAN-8, UPC-A) found in a PIL image, in reading order."""
    try:
        from pyzbar.pyzbar import decode
    except ImportError as e:  # pyzbar missing, or the zbar shared library is
        raise RuntimeError("Barcode photo scanning needs `pip install pyzbar` and the "
                           "zbar library (apt install libzbar0 / brew install zbar).") from e
    codes: list[str] = []
    for sym in decode(image.convert("L")):
        code = sym.data.decode("ascii", "ignore")
        if sym.type in _RETAIL_TYPES and is_valid_gtin(code) and code not in codes:
            codes.append(code)
    return codes
