import pytest
from PIL import Image, ImageDraw

from indiscan.scan import decode_barcodes, is_indian_gtin, is_valid_gtin

# EAN-13 encoding tables (L, G, R codes and the parity pattern chosen by the first digit).
L = ["0001101", "0011001", "0010011", "0111101", "0100011",
     "0110001", "0101111", "0111011", "0110111", "0001011"]
G = ["".join("1" if b == "0" else "0" for b in reversed(c)) for c in L]
R = ["".join("1" if b == "0" else "0" for b in c) for c in L]
PARITY = ["LLLLLL", "LLGLGG", "LLGGLG", "LLGGGL", "LGLLGG",
          "LGGLLG", "LGGGLL", "LGLGLG", "LGLGGL", "LGGLGL"]


def ean13_image(code: str, module: int = 3) -> Image.Image:
    left = "".join((L if p == "L" else G)[int(d)] for p, d in zip(PARITY[int(code[0])], code[1:7]))
    bits = "101" + left + "01010" + "".join(R[int(d)] for d in code[7:]) + "101"
    quiet = 12 * module
    img = Image.new("RGB", (len(bits) * module + 2 * quiet, 120), "white")
    draw = ImageDraw.Draw(img)
    for i, b in enumerate(bits):
        if b == "1":
            x = quiet + i * module
            draw.rectangle([x, 10, x + module - 1, 110], fill="black")
    return img


def test_gtin_checksum():
    assert is_valid_gtin("8901058852387")
    assert is_valid_gtin("4006381333931")
    assert is_valid_gtin("96385074")  # EAN-8
    assert not is_valid_gtin("8901058852388")
    assert not is_valid_gtin("89010588523")  # wrong length
    assert not is_valid_gtin("890105885238a")
    assert not is_valid_gtin("")


def test_indian_prefix():
    assert is_indian_gtin("8901058852387")
    assert not is_indian_gtin("4006381333931")
    assert not is_indian_gtin("8901058852388")  # bad check digit


def test_decode_barcode_from_photo():
    pytest.importorskip("pyzbar.pyzbar")
    assert decode_barcodes(ean13_image("8901058852387")) == ["8901058852387"]


def test_decode_blank_image_finds_nothing():
    pytest.importorskip("pyzbar.pyzbar")
    assert decode_barcodes(Image.new("RGB", (200, 100), "white")) == []
