---
title: IndiScan
emoji: 🧃
colorFrom: indigo
colorTo: pink
sdk: gradio
sdk_version: "4.15.0"
app_file: app.py
pinned: false
---

# IndiScan

A Yuka-style health rating for Indian packaged foods and drinks, scored **out of 1000**.

```
python -m indiscan --energy 450 --sugar 12 --sodium 400 --protein 5 -i "wheat flour, palm oil, INS 330"
python app.py          # Gradio UI
python -m indiscan --barcode 8901058852387   # Open Food Facts lookup
python -m indiscan --photo pack.jpg          # decode the barcode from a photo, then look it up
python -m indiscan --energy 540 --sodium 700 -i "potato, palm oil" --save 8901058852387 --name "Masala Chips"
python -m pytest tests
```

## Scanning

The web app's **Scan barcode** tab takes a photo (upload or webcam) or typed digits. The barcode is
decoded with zbar, its GS1 check digit is verified, and the product is fetched from Open Food Facts
and scored. Barcodes starting `890` are flagged as registered in India (GS1 India). Photo decoding
needs the zbar system library: `apt install libzbar0` (listed in `packages.txt` for Hugging Face
Spaces) or `brew install zbar`. If a product is not on Open Food Facts, use the **Enter label** tab.

## Local product database

Lots of Indian products are missing from Open Food Facts. Rate one from its label with a barcode
(the **Enter label** tab's barcode field, or `--save BARCODE` on the CLI) and it is stored in a local
JSON database; every later scan of that barcode checks this database first, then Open Food Facts.
Saved entries also override Open Food Facts data, so you can correct a wrong listing. The file is
`~/.indiscan/products.json` unless the `INDISCAN_DB` environment variable points elsewhere. Barcodes
must pass the GS1 check digit. On Hugging Face Spaces the disk is not persistent unless the Space
has persistent storage (point `INDISCAN_DB` at `/data/products.json`).

## The 1000-point formula (per 100 g, or per 100 ml for beverages)

| Part | Max | How it scores |
|---|---|---|
| Energy | 100 | full at ≤100 kcal, 0 at ≥550 (beverage: 10 / 60) |
| Sugar | 150 | full at ≤2 g, 0 at ≥25 g (beverage: 0.5 / 11) |
| Saturated fat | 100 | full at ≤1 g, 0 at ≥10 g (beverage: 0.5 / 3) |
| Trans fat | 50 | full at 0, 0 at ≥1 g (beverage: 0.5) |
| Sodium | 150 | full at ≤100 mg, 0 at ≥900 mg (beverage: 20 / 300) |
| Protein | 100 | 0 at ≤1 g, full at ≥15 g (beverage: 4) |
| Fibre | 100 | 0 at ≤1 g, full at ≥8 g (beverage: 2) |
| Wholesome ingredients | 50 | share of top-5 ingredients that are whole grains, pulses, nuts, fruit, veg, dairy |
| Additives & ingredient quality | 200 | 200 minus 15/40/80 per low/moderate/high-risk INS code or red-flag ingredient (palm oil, hydrogenated fat, maida, MSG…) |

Each nutrient is linear between its best and worst threshold. A high-risk additive or ≥2 g trans fat caps the score at 599.

Grades: **A** ≥800 Excellent · **B** ≥600 Good · **C** ≥400 Mediocre · **D** ≥200 Poor · **E** <200 Avoid.

Nutrients with no data (e.g. missing on Open Food Facts) earn half their points and are flagged, rather than counting as ideal.

Thresholds and the additive table (`indiscan/additives.py`) are plain data meant to be tuned.

## Roadmap
Nutrition-label OCR, healthier-alternative suggestions, Indian-brand price comparison.
