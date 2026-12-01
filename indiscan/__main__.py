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
p.add_argument("-b", "--barcode",
               help="look up the product in the local database, then Open Food Facts (overrides nutrition flags)")
p.add_argument("--photo", help="read the barcode from a photo (needs pyzbar + libzbar0)")
p.add_argument("-i", "--ingredients", default="")
p.add_argument("-c", "--category", choices=["food", "beverage"], default="food")
p.add_argument("--save", metavar="BARCODE",
               help="save this manually entered product to the local database under BARCODE")
p.add_argument("--name", default="", help="product name (with --save)")
p.add_argument("--brand", default="", help="brand (with --save)")
a = p.parse_args()
if a.save and (a.barcode or a.photo):
    p.error("--save is for manual entry; it cannot be combined with --barcode/--photo")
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
    from . import localdb
    try:
        prod, source = localdb.find(a.barcode)
    except (LookupError, ValueError) as e:
        p.error(f"{e}. Rate it from the label and add --save {a.barcode.strip()} to remember it.")
    n, a.ingredients, a.category = prod.nutrition, prod.ingredients, prod.category
    missing = prod.missing
    print(f"{prod.brand} {prod.name}".strip(), f"[source: {source}]",
          f"(missing data: {', '.join(prod.missing) or 'none'})")
else:
    missing = []
    n = Nutrition(**{k: getattr(a, k) for k in FLAGS})
    if a.save:
        from . import localdb
        from .openfoodfacts import Product
        try:
            path = localdb.save(Product(a.save, a.name, a.brand, a.ingredients, a.category, n, []))
        except ValueError as e:
            p.error(str(e))
        print(f"saved {a.save} to {path}")
print(json.dumps(score_product(n, a.ingredients, a.category, missing).to_dict(), indent=2))
