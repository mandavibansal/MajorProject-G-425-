"""Generate synthetic invoices (PNG/PDF) for testing. Usage: python scripts/make_samples.py [outdir]"""
import random
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
FONT_B = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def _font(size, bold=False):
    try:
        return ImageFont.truetype(FONT_B if bold else FONT, size)
    except OSError:
        return ImageFont.load_default()


def make_invoice(path, vendor, number, date, items, tax_rate=0.08, layout="a", total_override=None,
                 rotate=0.0, noise=False):
    img = Image.new("RGB", (1240, 1754), "white")
    d = ImageDraw.Draw(img)
    sub = round(sum(q * p for _, q, p in items), 2)
    tax = round(sub * tax_rate, 2)
    total = total_override if total_override is not None else round(sub + tax, 2)
    d.text((80, 80), vendor, font=_font(44, True), fill="black")
    d.text((80, 150), "123 Market Street, Springfield", font=_font(24), fill="black")
    if layout == "a":
        d.text((80, 230), "INVOICE", font=_font(36, True), fill="black")
        d.text((80, 300), f"Invoice No: {number}", font=_font(28), fill="black")
        d.text((80, 345), f"Invoice Date: {date}", font=_font(28), fill="black")
        d.text((80, 390), "Due Date: 30 Dec 2030", font=_font(28), fill="black")
    else:
        d.text((700, 230), "TAX INVOICE", font=_font(36, True), fill="black")
        d.text((700, 300), f"Bill # {number}", font=_font(28), fill="black")
        d.text((700, 345), f"Date: {date}", font=_font(28), fill="black")
    y = 520
    d.text((80, y), "Description", font=_font(26, True), fill="black")
    d.text((700, y), "Qty", font=_font(26, True), fill="black")
    d.text((900, y), "Amount", font=_font(26, True), fill="black")
    y += 55
    for name, q, p in items:
        d.text((80, y), name, font=_font(26), fill="black")
        d.text((700, y), str(q), font=_font(26), fill="black")
        d.text((900, y), f"{q * p:,.2f}", font=_font(26), fill="black")
        y += 48
    y += 60
    sym = "$" if layout == "a" else ""
    d.text((600, y), f"Subtotal: {sym}{sub:,.2f}", font=_font(28), fill="black"); y += 48
    d.text((600, y), f"Tax ({int(tax_rate*100)}%): {sym}{tax:,.2f}", font=_font(28), fill="black"); y += 48
    label = "Total Due" if layout == "a" else "Total"
    d.text((600, y), f"{label}: {sym}{total:,.2f}", font=_font(32, True), fill="black")
    if rotate:
        img = img.rotate(rotate, expand=False, fillcolor="white", resample=Image.BICUBIC)
    if noise:
        import numpy as np
        arr = np.array(img).astype("int16") + np.random.default_rng(1).normal(0, 12, (1754, 1240, 3)).astype("int16")
        img = Image.fromarray(arr.clip(0, 255).astype("uint8"))
    img.save(path)
    return {"subtotal": sub, "tax": tax, "total": total}


if __name__ == "__main__":
    out = Path(sys.argv[1] if len(sys.argv) > 1 else "samples"); out.mkdir(exist_ok=True, parents=True)
    random.seed(0)
    vendors = ["Acme Supplies Ltd", "Blue Harbor Traders", "Nova Office Mart", "Green Leaf Foods", "Zenith Tech Services"]
    for i, v in enumerate(vendors):
        items = [(f"Item {j}", random.randint(1, 5), random.choice([12.5, 40.0, 99.99, 250.0])) for j in range(3)]
        make_invoice(out / f"sample_{i}.png", v, f"INV-{1000+i}", f"{10+i} Mar 2025", items, layout="a" if i % 2 == 0 else "b")
    print("wrote", len(list(out.glob('*.png'))), "files to", out)
