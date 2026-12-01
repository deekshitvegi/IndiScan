import json

import pytest

from indiscan import Nutrition, localdb
from indiscan.openfoodfacts import Product

CODE = "8901058852387"  # valid EAN-13 check digit


def _product(code=CODE, **kw):
    return Product(code, kw.get("name", "Masala Chips"), "Desi Snacks", "potato, palm oil, salt",
                   kw.get("category", "food"), Nutrition(energy_kcal=540, sodium_mg=700), [])


def test_save_then_get_roundtrip(tmp_path):
    db = tmp_path / "sub" / "products.json"
    localdb.save(_product(), db)
    p = localdb.get(CODE, db)
    assert p.name == "Masala Chips" and p.brand == "Desi Snacks"
    assert p.nutrition.sodium_mg == 700 and p.category == "food"
    assert json.loads(db.read_text())[CODE]["updated"]


def test_save_replaces_existing(tmp_path):
    db = tmp_path / "p.json"
    localdb.save(_product(), db)
    localdb.save(_product(name="Masala Chips Lite"), db)
    assert [p.name for p in localdb.all_products(db)] == ["Masala Chips Lite"]


def test_get_missing_and_no_file(tmp_path):
    assert localdb.get(CODE, tmp_path / "none.json") is None


def test_rejects_bad_barcode_and_category(tmp_path):
    with pytest.raises(ValueError):
        localdb.save(_product(code="8901058852388"), tmp_path / "p.json")  # wrong check digit
    with pytest.raises(ValueError):
        localdb.save(_product(category="snack"), tmp_path / "p.json")


def test_env_var_selects_file(tmp_path, monkeypatch):
    monkeypatch.setenv("INDISCAN_DB", str(tmp_path / "env.json"))
    localdb.save(_product())
    assert (tmp_path / "env.json").exists()


def test_find_prefers_local_then_falls_back(tmp_path, monkeypatch):
    from indiscan import openfoodfacts
    db = tmp_path / "p.json"
    calls = []
    monkeypatch.setattr(openfoodfacts, "lookup", lambda c, timeout=10: calls.append(c) or _product(c, name="OFF"))

    localdb.save(_product(), db)
    p, src = localdb.find(CODE, db)
    assert (src, p.name, calls) == ("local", "Masala Chips", [])

    p, src = localdb.find("4006381333931", db)
    assert (src, p.name, calls) == ("openfoodfacts", "OFF", ["4006381333931"])


def test_saved_product_scores_like_manual_entry(tmp_path):
    from indiscan import score_product
    db = tmp_path / "p.json"
    prod = _product()
    localdb.save(prod, db)
    back = localdb.get(CODE, db)
    assert score_product(back.nutrition, back.ingredients, back.category).score == \
        score_product(prod.nutrition, prod.ingredients, prod.category).score
