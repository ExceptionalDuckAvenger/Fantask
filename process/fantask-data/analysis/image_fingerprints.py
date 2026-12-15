"""Beregner et lille gråtone-fingeraftryk (16x16) for hver thumbnail og
afstanden til Fantasks 'billede mangler'-pladsholder. Gemmer data/image_check.json."""
import json, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
THUMBS = ROOT / "images" / "thumbs"
REF_ID = "197554"  # kendt pladsholder (byte-identisk med 41 andre)

def fp(path):
    with Image.open(path) as im:
        g = im.convert("L").resize((16, 16), Image.BILINEAR)
        return list(g.getdata()), im.size

ref, _ = fp(THUMBS / f"{REF_ID}.jpg")
out = {}
files = sorted(THUMBS.glob("*.jpg"))
for i, f in enumerate(files):
    try:
        v, size = fp(f)
    except Exception as e:
        out[f.stem] = {"error": str(e)}
        continue
    dist = sum(abs(a - b) for a, b in zip(v, ref)) / len(v)
    mean = sum(v) / len(v)
    spread = max(v) - min(v)
    out[f.stem] = {"dist": round(dist, 2), "w": size[0], "h": size[1],
                   "mean": round(mean, 1), "spread": spread, "bytes": f.stat().st_size}
    if i % 5000 == 0:
        print(i, file=sys.stderr)
(ROOT / "data" / "image_check.json").write_text(json.dumps(out))
print(len(out))
