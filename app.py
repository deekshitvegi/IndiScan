"""Gradio UI for IndiScan.

Tab 1 "Scan barcode": snap/upload a photo of the barcode (or type the digits); nutrition
comes from Open Food Facts. Tab 2 "Enter label": type nutrition per 100 g / 100 ml.
"""
import gradio as gr

from indiscan import Nutrition, score_product
from indiscan.openfoodfacts import lookup
from indiscan.scan import decode_barcodes, is_indian_gtin, is_valid_gtin


def _render(r, header=""):
    rows = [[k, v] for k, v in r.components.items()]
    title = f"{r.score} / 1000  —  Grade {r.grade} ({r.label})"
    return (header + "\n" + title).strip(), rows, "\n".join(r.flags) or "None"


def rate(category, energy, sugar, sat_fat, trans_fat, sodium, protein, fibre, ingredients):
    r = score_product(Nutrition(energy, sugar, sat_fat, trans_fat, sodium, protein, fibre),
                      ingredients, category)
    return _render(r)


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
        prod = lookup(code)
    except LookupError as e:
        raise gr.Error(f"{e}. Use the 'Enter label' tab to rate it from the pack.")
    except Exception as e:  # network / API errors
        raise gr.Error(f"Lookup failed: {e}")
    origin = "Indian barcode (GS1 890)" if is_indian_gtin(code) else "non-Indian barcode prefix"
    header = f"{prod.brand} {prod.name}".strip() or "Unnamed product"
    header += f"  [{code}, {origin}, {prod.category}]"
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
     gr.Textbox(label="Ingredients (as printed on label)", lines=3)],
    OUTPUTS(), allow_flagging="never")

demo = gr.TabbedInterface([scan_tab, label_tab], ["Scan barcode", "Enter label"],
                          title="IndiScan — Indian product health rating out of 1000")

if __name__ == "__main__":
    demo.launch()
