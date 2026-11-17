"""CLI: python -m indiscan --sugar 12 --sodium 400 --protein 5 -i "wheat flour, palm oil, INS 330" """
import argparse
import json

from . import Nutrition, score_product

FLAGS = {"energy_kcal": "--energy", "sugar_g": "--sugar", "saturated_fat_g": "--sat-fat",
         "trans_fat_g": "--trans-fat", "sodium_mg": "--sodium", "protein_g": "--protein",
         "fibre_g": "--fibre"}

p = argparse.ArgumentParser(prog="indiscan", description="Rate a product out of 1000 (per 100 g / 100 ml).")
for dest, flag in FLAGS.items():
    p.add_argument(flag, dest=dest, type=float, default=0.0)
p.add_argument("-b", "--barcode", help="look up nutrition on Open Food Facts (overrides nutrition flags)")
p.add_argument("--photo", help="read the barcode from a photo (needs pyzbar + libzbar0)")
p.add_argument("-i", "--ingredients", default="")
p.add_argument("-c", "--category", choices=["food", "beverage"], default="food")
a = p.parse_args()
if a.photo:
    from PIL import Image
    from .scan import decode_barcodes
    try:
        codes = decode_barcodes(Image.open(a.photo))
    except (OSError, RuntimeError) as e:
        p.error(str(e))
    if not codes:
        p.error(f"no EAN/UPC barcode found in {a.photo}")
    a.barcode = codes[0]
if a.barcode:
    from .openfoodfacts import lookup
    try:
        prod = lookup(a.barcode)
    except (LookupError, ValueError) as e:
        p.error(str(e))
    n, a.ingredients, a.category = prod.nutrition, prod.ingredients, prod.category
    missing = prod.missing
    print(f"{prod.brand} {prod.name}".strip(), f"(missing data: {', '.join(prod.missing) or 'none'})")
else:
    missing = []
    n = Nutrition(**{k: getattr(a, k) for k in FLAGS})
print(json.dumps(score_product(n, a.ingredients, a.category, missing).to_dict(), indent=2))
