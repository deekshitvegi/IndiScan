"""Local product database: products rated from the pack, keyed by barcode.

Many Indian products are missing from Open Food Facts. When someone rates one from its
label with a barcode, it is saved here so the next scan of that barcode finds it.

Storage is a single JSON file (default ``~/.indiscan/products.json``, override with the
``INDISCAN_DB`` environment variable). Each entry holds what is needed to re-score it:
name, brand, category, ingredients, nutrition per 100 g / 100 ml, and the fields with no data.
"""
from __future__ import annotations

import json
import os
import tempfile
from dataclasses import asdict, fields
from datetime import datetime, timezone
from pathlib import Path

from .openfoodfacts import Product
from .scan import is_valid_gtin
from .scoring import Nutrition

_NUTRITION_FIELDS = {f.name for f in fields(Nutrition)}


def db_path() -> Path:
    return Path(os.environ.get("INDISCAN_DB") or Path.home() / ".indiscan" / "products.json")


def _load(path: Path) -> dict:
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return {}
    if not isinstance(data, dict):
        raise ValueError(f"{path} is not an IndiScan product database")
    return data


def _to_product(code: str, e: dict) -> Product:
    n = Nutrition(**{k: float(v) for k, v in (e.get("nutrition") or {}).items()
                     if k in _NUTRITION_FIELDS})
    return Product(code, e.get("name", ""), e.get("brand", ""), e.get("ingredients", ""),
                   e.get("category", "food"), n, list(e.get("missing", [])))


def get(code: str, path: Path | None = None) -> Product | None:
    """Return the saved product for `code`, or None."""
    e = _load(path or db_path()).get(code.strip())
    return None if e is None else _to_product(code.strip(), e)


def save(product: Product, path: Path | None = None) -> Path:
    """Insert or replace `product` (keyed by its barcode). Writes atomically."""
    code = product.barcode.strip()
    if not is_valid_gtin(code):
        raise ValueError(f"{code} is not a valid EAN/UPC barcode (check digit mismatch)")
    if product.category not in ("food", "beverage"):
        raise ValueError("category must be 'food' or 'beverage'")
    path = path or db_path()
    data = _load(path)
    data[code] = {
        "name": product.name, "brand": product.brand, "category": product.category,
        "ingredients": product.ingredients, "nutrition": asdict(product.nutrition),
        "missing": list(product.missing),
        "updated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False, sort_keys=True)
    os.replace(tmp, path)
    return path


def all_products(path: Path | None = None) -> list[Product]:
    return [_to_product(c, e) for c, e in sorted(_load(path or db_path()).items())]


def find(code: str, path: Path | None = None, timeout: float = 10.0) -> tuple[Product, str]:
    """Look `code` up locally first, then on Open Food Facts.

    Returns (product, source) where source is "local" or "openfoodfacts".
    Raises LookupError if neither has it.
    """
    local = get(code, path)
    if local is not None:
        return local, "local"
    from .openfoodfacts import lookup
    return lookup(code, timeout=timeout), "openfoodfacts"
