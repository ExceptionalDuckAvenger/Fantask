#!/usr/bin/env python3
"""
Undersøgelse af billedkvalitet over år.

    .venv/bin/python analysis/image_quality.py thumbs        # alle lokale thumbnails
    .venv/bin/python analysis/image_quality.py large [N]     # stikprøve: N store covers pr. år (default 20)

Store covers hentes ind i hukommelsen og gemmes ikke; kun målingerne gemmes.
Output: data/analysis/thumb_quality.json og data/analysis/large_sample.json
"""
import io
import json
import random
import ssl
import statistics as st
import sys
import time
import urllib.request
from collections import defaultdict
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "analysis"
# python.org-Python på macOS mangler ofte rodcertifikater; brug systemets bundle hvis det findes
_CAFILE = "/etc/ssl/cert.pem"
CTX = ssl.create_default_context(cafile=_CAFILE if Path(_CAFILE).exists() else None)
UA = "Mozilla/5.0 (compatible; fantask-archive-research/0.1)"

# IJG-standardens luminans-kvantiseringstabel (kvalitet 50)
STD_LUMA = [16, 11, 10, 16, 24, 40, 51, 61, 12, 12, 14, 19, 26, 58, 60, 55,
            14, 13, 16, 24, 40, 57, 69, 56, 14, 17, 22, 29, 51, 87, 80, 62,
            18, 22, 37, 56, 68, 109, 103, 77, 24, 35, 55, 64, 81, 104, 113, 92,
            49, 64, 78, 87, 103, 121, 120, 101, 72, 92, 95, 98, 112, 100, 103, 99]


def _scaled_sum(q):
    s = 5000 / q if q < 50 else 200 - 2 * q
    return sum(min(255, max(1, (v * s + 50) // 100)) for v in STD_LUMA)


SUMS = {q: _scaled_sum(q) for q in range(1, 101)}


def jpeg_quality(im):
    """Estimeret IJG-kvalitet (1-100) ud fra luminanstabellen. Summen er uafhængig af zigzag-rækkefølge."""
    qt = getattr(im, "quantization", None)
    if not qt:
        return None
    total = sum(qt[0])
    return min(SUMS, key=lambda q: abs(SUMS[q] - total))


def measure(data):
    im = Image.open(io.BytesIO(data))
    w, h = im.size
    sub = None
    try:
        from PIL import JpegImagePlugin
        sub = {0: "4:4:4", 1: "4:2:2", 2: "4:2:0"}.get(JpegImagePlugin.get_sampling(im))
    except Exception:
        pass
    return {
        "w": w, "h": h, "bytes": len(data), "format": im.format, "mode": im.mode,
        "quality": jpeg_quality(im), "subsampling": sub,
        "progressive": bool(im.info.get("progressive") or im.info.get("progression")),
        "bpp": round(len(data) * 8 / (w * h), 3),  # bits pr. pixel
    }


def load_comics():
    return json.loads((ROOT / "data" / "db" / "comics.json").read_text(encoding="utf-8"))


def run_thumbs():
    out = []
    for c in load_comics():
        if c["image_status"] != "ok":
            continue
        f = ROOT / c["image_thumb"]
        try:
            m = measure(f.read_bytes())
        except Exception as e:
            m = {"error": str(e)}
        out.append({"id": c["id"], "year": c["year"], **m})
    (OUT / "thumb_quality.json").write_text(json.dumps(out))
    print(len(out), "thumbnails målt")


def run_large(n):
    random.seed(42)
    by_year = defaultdict(list)
    for c in load_comics():
        if c["image_status"] == "ok" and c.get("cover_large_url"):
            by_year[c["year"]].append(c)
    out_file = OUT / "large_sample.json"
    done = {r["id"]: r for r in json.loads(out_file.read_text())} if out_file.exists() else {}
    results = list(done.values())
    for y in sorted(by_year):
        pick = random.sample(by_year[y], min(n, len(by_year[y])))
        for c in pick:
            if c["id"] in done:
                continue
            try:
                req = urllib.request.Request(c["cover_large_url"], headers={"User-Agent": UA})
                with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
                    data = r.read()
                m = measure(data)
            except Exception as e:
                m = {"error": str(e)}
            rec = {"id": c["id"], "year": y, **m}
            results.append(rec)
            time.sleep(0.5)
        out_file.write_text(json.dumps(results))
        print(y, len(pick), flush=True)
    print(len(results), "store covers målt")


if __name__ == "__main__":
    if sys.argv[1] == "thumbs":
        run_thumbs()
    else:
        run_large(int(sys.argv[2]) if len(sys.argv) > 2 else 20)
