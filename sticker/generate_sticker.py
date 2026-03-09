"""
Generate a 58×40 mm black-and-white SVG sticker for Xprinter 365B.

Usage:
    python sticker/generate_sticker.py [URL]

Defaults to https://example.up.railway.app if no URL is given.
Output: sticker/sticker_58x40.svg
"""

import sys
import os
import qrcode
import qrcode.image.svg


def mm(val: float) -> float:
    """Convert millimetres to SVG user units (1 mm ≈ 3.7795 px at 96 dpi)."""
    return round(val * 3.7795, 2)


def generate_sticker(url: str, output_path: str):
    # --- Dimensions (mm) -------------------------------------------------
    STICKER_W = 58
    STICKER_H = 40
    MARGIN = 2
    QR_SIZE = 25  # mm (> 20 mm requirement)

    w = mm(STICKER_W)
    h = mm(STICKER_H)
    m = mm(MARGIN)
    qr_px = mm(QR_SIZE)

    # --- Generate QR code as SVG path ------------------------------------
    factory = qrcode.image.svg.SvgPathImage
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=0,
    )
    qr.add_data(url)
    qr.make(fit=True)
    img = qr.make_image(image_factory=factory)

    # Extract the <path> from the generated SVG
    svg_str = img.to_string().decode("utf-8")
    # Find path d attribute
    import re
    path_match = re.search(r'd="([^"]+)"', svg_str)
    qr_path_d = path_match.group(1) if path_match else ""

    # Get the viewBox of the QR SVG to know its coordinate system
    vb_match = re.search(r'viewBox="([^"]+)"', svg_str)
    qr_vb = vb_match.group(1) if vb_match else "0 0 100 100"
    qr_vb_parts = qr_vb.split()
    qr_native_size = float(qr_vb_parts[2])  # width == height for QR

    # --- Build the sticker SVG -------------------------------------------
    # QR position: centered horizontally, shifted slightly up
    qr_x = (w - qr_px) / 2
    qr_y = mm(6)

    # Scale factor for QR path
    qr_scale = qr_px / qr_native_size

    # Brand text position
    brand_y = mm(3.5)

    # Bottom text
    bottom_text_y = mm(STICKER_H - MARGIN - 1.5)

    svg = f"""<?xml version="1.0" encoding="UTF-8"?>
<svg xmlns="http://www.w3.org/2000/svg"
     width="{w}" height="{h}"
     viewBox="0 0 {w} {h}">

  <!-- Background -->
  <rect width="{w}" height="{h}" fill="white"/>

  <!-- Border (cut line, optional) -->
  <rect x="0.5" y="0.5" width="{w - 1}" height="{h - 1}"
        fill="none" stroke="#000" stroke-width="0.5"
        rx="{mm(2)}" ry="{mm(2)}"/>

  <!-- Brand name -->
  <text x="{w / 2}" y="{brand_y}"
        font-family="Arial, Helvetica, sans-serif"
        font-size="{mm(3)}" font-weight="bold"
        text-anchor="middle" fill="#000">Techshop</text>

  <!-- QR Code -->
  <g transform="translate({qr_x},{qr_y}) scale({qr_scale})">
    <path d="{qr_path_d}" fill="#000"/>
  </g>

  <!-- Bottom text -->
  <text x="{w / 2}" y="{bottom_text_y}"
        font-family="Arial, Helvetica, sans-serif"
        font-size="{mm(2)}" font-weight="normal"
        text-anchor="middle" fill="#000">Наведи камеру 📷</text>
</svg>"""

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(svg)

    print(f"✅ Sticker saved: {output_path}")
    print(f"   Size: {STICKER_W}×{STICKER_H} mm | QR: {QR_SIZE}×{QR_SIZE} mm")
    print(f"   URL:  {url}")


if __name__ == "__main__":
    target_url = sys.argv[1] if len(sys.argv) > 1 else "https://techshop-sticker.up.railway.app"
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sticker_58x40.svg")
    generate_sticker(target_url, out)
