"""Gradio UI for IndiScan.

Tab 1 "Scan barcode": snap/upload a photo of the barcode (or type the digits); nutrition
comes from the local product database, else Open Food Facts. Tab 2 "Enter label": type
nutrition per 100 g / 100 ml; with a barcode, the product is saved to the local database so
later scans find it (set INDISCAN_DB to choose the file).
"""
import gradio as gr

from indiscan import Nutrition, localdb, score_product
from indiscan.openfoodfacts import Product
from indiscan.scan import decode_barcodes, is_indian_gtin, is_valid_gtin


def _render(r, header=""):
    rows = [[k, v] for k, v in r.components.items()]
    title = f"{r.score} / 1000  —  Grade {r.grade} ({r.label})"
    return (header + "\n" + title).strip(), rows, "\n".join(r.flags) or "None"


def rate(category, energy, sugar, sat_fat, trans_fat, sodium, protein, fibre, ingredients,
         barcode="", name="", brand=""):
    n = Nutrition(*(float(v or 0) for v in (energy, sugar, sat_fat, trans_fat, sodium, protein, fibre)))
    try:
        r = score_product(n, ingredients, category)
    except ValueError as e:
        raise gr.Error(str(e))
    header = ""
    code = (barcode or "").strip()
    if code:
        try:
            localdb.save(Product(code, (name or "").strip(), (brand or "").strip(),
                                 ingredients or "", category, n, []))
        except (ValueError, OSError) as e:
            raise gr.Error(f"Not saved: {e}")
        header = f"Saved {code} to the local database — scanning it will now find it."
    return _render(r, header)


def rate_barcode(image, typed_code):
    code = (typed_code or "").strip()
    if image is not None and not code:
        try:
            codes = decode_barcodes(image)
        except RuntimeError as e:
            raise gr.Error(str(e))
        if not codes:
            raise gr.Error("No barcode found in the photo. Try a sharper, closer shot or type the number.")
        code = codes[0]
    if not code:
        raise gr.Error("Upload a barcode photo or type the barcode number.")
    if not is_valid_gtin(code):
        raise gr.Error(f"{code} is not a valid EAN/UPC barcode (check digit mismatch).")
    try:
        prod, source = localdb.find(code)
    except LookupError as e:
        raise gr.Error(f"{e}. Use the 'Enter label' tab to rate it from the pack.")
    except Exception as e:  # network / API errors
        raise gr.Error(f"Lookup failed: {e}")
    origin = "Indian barcode (GS1 890)" if is_indian_gtin(code) else "non-Indian barcode prefix"
    header = f"{prod.brand} {prod.name}".strip() or "Unnamed product"
    src = "local database" if source == "local" else "Open Food Facts"
    header += f"  [{code}, {origin}, {prod.category}, from {src}]"
    return _render(score_product(prod.nutrition, prod.ingredients, prod.category, prod.missing), header)


def OUTPUTS():
    return [gr.Textbox(label="IndiScan score", lines=2),
            gr.Dataframe(headers=["Component", "Points"], label="Breakdown"),
            gr.Textbox(label="Flags")]


scan_tab = gr.Interface(
    rate_barcode,
    [gr.Image(type="pil", sources=["upload", "webcam"], label="Barcode photo"),
     gr.Textbox(label="…or type the barcode number", placeholder="8901058852387")],
    OUTPUTS(), allow_flagging="never")

label_tab = gr.Interface(
    rate,
    [gr.Radio(["food", "beverage"], value="food", label="Category"),
     gr.Number(label="Energy (kcal)", value=0), gr.Number(label="Sugar (g)", value=0),
     gr.Number(label="Saturated fat (g)", value=0), gr.Number(label="Trans fat (g)", value=0),
     gr.Number(label="Sodium (mg)", value=0), gr.Number(label="Protein (g)", value=0),
     gr.Number(label="Fibre (g)", value=0),
     gr.Textbox(label="Ingredients (as printed on label)", lines=3),
     gr.Textbox(label="Barcode (optional — saves the product for future scans)"),
     gr.Textbox(label="Product name (optional)"), gr.Textbox(label="Brand (optional)")],
    OUTPUTS(), allow_flagging="never")

demo = gr.TabbedInterface([scan_tab, label_tab], ["Scan barcode", "Enter label"],
                          title="IndiScan — Indian product health rating out of 1000")

if __name__ == "__main__":
    demo.launch()
