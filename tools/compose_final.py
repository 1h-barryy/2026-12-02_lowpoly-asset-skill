"""Compose <asset>/review/final/<asset>_review.png: material views + gameplay strip (+ turnaround gate sheets if any).
  python compose_final.py EN_X "title line"
"""
import sys, os
from PIL import Image, ImageDraw

ROOT = r"C:\1h-barry\机器坏人的program\SandBox"
name, title = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else ""
A = os.path.join(ROOT, name, "review")
views = [("game cam", "low/material_ref.png"), ("front", "low/material_front.png"), ("side", "low/material_side.png"),
         ("three-quarter", "low/material_threequarter.png"), ("clay 3/4", "low/clay_threequarter.png")]
T = 420
tiles = []
for label, rel in views:
    p = os.path.join(A, rel)
    if os.path.exists(p):
        im = Image.open(p).convert("RGBA")
        bg = Image.new("RGBA", im.size, (236, 238, 242, 255)); bg.alpha_composite(im)
        tiles.append((label, bg.convert("RGB").resize((T, T), Image.LANCZOS)))
gp = os.path.join(A, "low", "material_gameplay_96px.png")
gates = [os.path.join(A, "gate", "compare_%s.png" % az) for az in ("000", "090", "180", "270")]
gates = [g for g in gates if os.path.exists(g)]
gw = T * len(tiles)
rows_h = 40 + T + 30
gate_imgs = []
for g in gates:
    im = Image.open(g).convert("RGB")
    im = im.resize((gw // 2, int(im.height * (gw // 2) / im.width)), Image.LANCZOS)
    gate_imgs.append(im)
gh = sum(im.height for im in gate_imgs[::2]) if gate_imgs else 0
sheet = Image.new("RGB", (gw, rows_h + gh + (30 if gate_imgs else 0)), (40, 40, 44))
d = ImageDraw.Draw(sheet)
d.text((10, 12), "%s  %s" % (name, title), fill=(240, 240, 240))
for i, (label, im) in enumerate(tiles):
    sheet.paste(im, (i * T, 40))
    d.text((i * T + 8, 40 + T + 8), label, fill=(220, 220, 220))
if os.path.exists(gp):
    g = Image.open(gp).convert("RGBA"); bg = Image.new("RGBA", g.size, (236, 238, 242, 255)); bg.alpha_composite(g)
    g = bg.convert("RGB").resize((96, 96), Image.NEAREST)
    sheet.paste(g, (gw - 104, 48)); d.text((gw - 104, 148), "96 px", fill=(40, 40, 40))
if gate_imgs:
    d.text((10, rows_h + 8), "turnaround gate 0 / 90 / 180 / 270 (ref | render | overlay)", fill=(220, 220, 220))
    y = rows_h + 30
    for k in range(0, len(gate_imgs), 2):
        sheet.paste(gate_imgs[k], (0, y))
        if k + 1 < len(gate_imgs):
            sheet.paste(gate_imgs[k + 1], (gw // 2, y))
        y += gate_imgs[k].height
out = os.path.join(A, "final"); os.makedirs(out, exist_ok=True)
sheet.save(os.path.join(out, name + "_review.png"))
print("SHEET", os.path.join(out, name + "_review.png"))
