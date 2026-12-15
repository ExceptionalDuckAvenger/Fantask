#!/usr/bin/env python3
"""
Scraper til Fantasks blad-arkiv (Amerikanske blade, tid=1).

Brug:
    python3 scrape.py                 # fortsæt hvor den slap (eller start forfra)
    python3 scrape.py --status        # vis hvor langt vi er
    python3 scrape.py --pages 1-5     # kør bestemte sider (springer ikke færdige over)
    python3 scrape.py --no-details    # spring detaljesider over (hurtigere, færre felter)
    python3 scrape.py --large         # hent også store covers (fylder meget, ~0,5 MB/stk)

Genoptagelse:
    data/progress.json husker hvilke sider der er helt færdige. Blade der allerede
    er hentet (detaljer + thumbnail) springes over uden nye requests. Mister scriptet
    nettet, venter det op til ~10 min og stopper så pænt; kør bare igen senere.
    Ctrl+C gemmer også inden det stopper.

Output:
    data/comics.json        alle blade (nøgle = id)
    data/progress.json      fremdrift
    images/thumbs/<id>.jpg  lille cover (150px)
    images/large/<id>.jpg   stort cover (kun med --large)
Kun Python-standardbibliotek.
"""
import argparse
import html
import json
import re
import signal
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

BASE = "https://www.fantask.dk"
LIST_URL = BASE + "/browse.asp?category=comics&tid=1&pg={pg}"
DETAIL_URL = BASE + "/detail.asp?category=comics&itemid={id}"
UA = "Mozilla/5.0 (compatible; fantask-archive-research/0.1)"

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "comics.json"
PROGRESS_FILE = ROOT / "data" / "progress.json"
THUMB_DIR = ROOT / "images" / "thumbs"
LARGE_DIR = ROOT / "images" / "large"

DELAY = 1.0  # sekunder mellem requests

# python.org-Python på macOS mangler ofte rodcertifikater; brug systemets bundle hvis det findes
_CAFILE = "/etc/ssl/cert.pem"
SSL_CTX = ssl.create_default_context(cafile=_CAFILE if Path(_CAFILE).exists() else None)


class Offline(Exception):
    """Nettet (eller sitet) er væk i længere tid -> gem og stop."""


OFFLINE_WAITS = [10, 30, 60, 120, 180, 240]  # sek., i alt ~10 min


def fetch(url, binary=False, retries=3):
    """Returnerer data, None ved 404, eller rejser Offline hvis vi ikke kan nå sitet."""
    waits = [DELAY * 2, DELAY * 4][: retries - 1] + OFFLINE_WAITS
    err = None
    for attempt in range(len(waits) + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=30, context=SSL_CTX) as r:
                data = r.read()
            time.sleep(DELAY)
            return data if binary else data.decode("utf-8", errors="replace")
        except urllib.error.HTTPError as e:
            if e.code == 404:
                return None
            err = e
        except Exception as e:  # netværksfejl, timeout, DNS
            err = e
        if attempt < len(waits):
            if attempt >= retries - 1:
                print(f"  ... ingen forbindelse ({err}); prøver igen om {waits[attempt]:.0f}s", flush=True)
            time.sleep(waits[attempt])
    raise Offline(f"{url}: {err}")


def clean(s):
    if s is None:
        return None
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s).replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip() or None


def first(pattern, text, flags=re.S):
    m = re.search(pattern, text, flags)
    return m.group(1) if m else None


def split_title(title):
    """'100 Bullets nr. 33.' -> ('100 Bullets', '33')"""
    m = re.match(r"^(.*?)\s+nr\.\s*(.+?)\.?\s*$", title or "")
    if m:
        return m.group(1).strip(), m.group(2).strip()
    return title, None


def parse_product_block(block):
    pid = first(r'data-product-id="(\d+)"', block)
    title = clean(first(r'<span itemprop="name">(.*?)</span>', block))
    series, issue = split_title(title)
    sid = first(r"sid=(\d+)[^\"]*\"[^>]*title=\"Se alle titler i samme serie\"", block)
    aid = first(r"aid=(\d+)[^\"]*\"[^>]*title=\"Se alle titler af samme forfatter\"", block)
    price = first(r'<meta itemprop="price" content="([\d.,]+)"', block)
    availability = first(r'itemprop="availability" href="https?://schema.org/(\w+)"', block)
    thumb = first(r'data-cover="([^"]+)"', block)
    return {
        "id": int(pid),
        "title": title,
        "series": series,
        "issue": issue,
        "series_id": int(sid) if sid else None,
        "author_id": int(aid) if aid else None,
        "category": clean(first(r'product__tag__cat">(.*?)</span>', block)),
        "type": clean(first(r'product__tag__type">(.*?)</a>', block)),
        "price_dkk": float(price.replace(",", ".")) if price else None,
        "availability": availability,
        "url": DETAIL_URL.format(id=pid),
        "cover_thumb_url": thumb.replace(".dk//", ".dk/") if thumb else None,
    }


def parse_list_page(page_html):
    # Hver vare starter med <div itemscope itemtype="http://schema.org/Product" class="product"
    parts = re.split(r'(?=<div itemscope itemtype="http://schema.org/Product")', page_html)
    items = [parse_product_block(p) for p in parts[1:] if "data-product-id" in p]
    total = first(r'class="pagination__total">\s*/\s*(\d+)', page_html)
    return items, int(total) if total else None


def parse_detail(page_html):
    out = {}
    desc_html = first(r'<div class="product__description">(.*?)</div>', page_html)
    large = first(r'href="([^"]+)"[^>]*data-js="coverzoom"', page_html)
    if large:
        out["cover_large_url"] = large.replace(".dk//", ".dk/")
    if desc_html:
        out["description_raw"] = clean(desc_html)
        pub = first(r"Udgivet af\s*(.*?)</p>", desc_html)
        if pub:
            pub = clean(pub)
            m = re.match(r"^(.*?)\s*(\d{4})?$", pub)
            out["publisher"] = (m.group(1) or "").strip() or None
            out["year"] = int(m.group(2)) if m.group(2) else None
        creators = re.findall(r"<strong>(.*?)</strong>", desc_html, re.S)
        names = []
        for c in creators:
            for n in re.split(r"<br\s*/?>|,|&amp;| og ", c):
                n = clean(n)
                if n:
                    names.append(n)
        out["creators"] = names
    return out


def download(url, dest):
    if not url:
        return False
    if dest.exists():
        return True
    data = fetch(url, binary=True)
    if not data:
        return False
    tmp = dest.with_suffix(".part")
    tmp.write_bytes(data)
    tmp.replace(dest)  # ingen halve billeder hvis vi afbrydes
    return True


def parse_pages(spec):
    if "-" in spec:
        a, b = spec.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(spec)]


def write_json(path, obj):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(path)  # atomisk: filen er aldrig halvt skrevet


def load_progress():
    if PROGRESS_FILE.exists():
        p = json.loads(PROGRESS_FILE.read_text(encoding="utf-8"))
        p["completed_pages"] = set(p.get("completed_pages", []))
        return p
    return {"completed_pages": set(), "total_pages": None}


def save_progress(prog):
    done = sorted(prog["completed_pages"])
    total = prog.get("total_pages")
    remaining = [p for p in range(1, total + 1) if p not in prog["completed_pages"]] if total else None
    write_json(PROGRESS_FILE, {
        "total_pages": total,
        "completed_count": len(done),
        "next_page": remaining[0] if remaining else None,
        "updated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "completed_pages": done,
    })


def save_db(db, total_pages):
    write_json(DATA_FILE, {
        "source": "https://fantask.dk/browse.asp?category=comics&tid=1",
        "total_pages_on_site": total_pages,
        "count": len(db),
        "comics": sorted(db.values(), key=lambda c: (c.get("list_page", 0), c["title"] or "")),
    })


def item_done(old, args):
    """Er bladet allerede hentet så meget som denne kørsel kræver?"""
    if not old:
        return False
    if not args.no_details and not (old.get("detail_done") or "cover_large_url" in old):
        return False
    if not args.no_images and not (THUMB_DIR / f"{old['id']}.jpg").exists():
        return False
    if args.large and old.get("cover_large_url") and not (LARGE_DIR / f"{old['id']}.jpg").exists():
        return False
    return True


def print_status(prog, db):
    total = prog.get("total_pages")
    done = len(prog["completed_pages"])
    print(f"Sider færdige: {done}" + (f" / {total} ({done / total:.1%})" if total else ""))
    print(f"Blade i databasen: {len(db)}")
    if total:
        remaining = [p for p in range(1, total + 1) if p not in prog["completed_pages"]]
        if remaining:
            print(f"Næste side: {remaining[0]}  (mangler {len(remaining)} sider, "
                  f"ca. {len(remaining) * 50 / 3600:.1f} timer)")
        else:
            print("Alle sider er færdige.")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", help="fx 1 eller 1-10 (default: alle sider der ikke er færdige)")
    ap.add_argument("--status", action="store_true", help="vis fremdrift og stop")
    ap.add_argument("--no-details", action="store_true")
    ap.add_argument("--no-images", action="store_true")
    ap.add_argument("--large", action="store_true", help="hent også store covers")
    args = ap.parse_args()

    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    LARGE_DIR.mkdir(parents=True, exist_ok=True)

    db = {}
    if DATA_FILE.exists():
        existing = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        db = {c["id"]: c for c in existing.get("comics", [])}
    prog = load_progress()

    if args.status:
        print_status(prog, db)
        return

    explicit = args.pages is not None
    queue = parse_pages(args.pages) if explicit else None
    total_pages = prog.get("total_pages")

    def pending():
        if explicit:
            return queue
        if not total_pages:
            return [1]  # kender ikke antal sider endnu; side 1 fortæller det
        return [p for p in range(1, total_pages + 1) if p not in prog["completed_pages"]]

    # 'kill <pid>' (SIGTERM) gemmer også pænt, ligesom Ctrl+C
    def _term(signum, frame):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, _term)

    started = time.time()
    pages_this_run = 0
    try:
        while True:
            todo = pending()
            if not todo:
                break
            pg = todo[0]
            print(f"Side {pg} ...", flush=True)
            page = fetch(LIST_URL.format(pg=pg))
            if not page:
                print(f"  ! side {pg} findes ikke (404)")
                prog["completed_pages"].add(pg)
                if explicit:
                    queue.pop(0)
                continue
            items, tp = parse_list_page(page)
            if tp:
                total_pages = prog["total_pages"] = tp
            print(f"  {len(items)} blade (side {pg} af {total_pages})", flush=True)

            for it in items:
                old = db.get(it["id"])
                if item_done(old, args):
                    # opdatér kun listefelter (pris, lager, side) - ingen nye requests
                    old.update(it)
                    old["list_page"] = pg
                    continue
                it["list_page"] = pg
                if not args.no_details:
                    d = fetch(it["url"])
                    if d:
                        it.update(parse_detail(d))
                        it["detail_done"] = True
                if not args.no_images:
                    if download(it.get("cover_thumb_url"), THUMB_DIR / f"{it['id']}.jpg"):
                        it["image_thumb"] = f"images/thumbs/{it['id']}.jpg"
                large_file = LARGE_DIR / f"{it['id']}.jpg"
                if args.large and not args.no_images:
                    download(it.get("cover_large_url") or (old or {}).get("cover_large_url"), large_file)
                if large_file.exists():
                    it["image_large"] = f"images/large/{it['id']}.jpg"
                it["scraped_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
                db[it["id"]] = {**(old or {}), **it}
                print(f"  - {it['id']}: {it['title']}", flush=True)

            # siden er kun færdig når alle blade er hentet uden netværksfejl
            prog["completed_pages"].add(pg)
            if explicit:
                queue.pop(0)
            save_db(db, total_pages)
            save_progress(prog)
            pages_this_run += 1
            if total_pages:
                left = total_pages - len(prog["completed_pages"])
                rate = (time.time() - started) / pages_this_run
                print(f"  ✓ {len(prog['completed_pages'])}/{total_pages} sider færdige, "
                      f"ca. {left * rate / 3600:.1f} timer tilbage", flush=True)

    except Offline as e:
        save_db(db, total_pages)
        save_progress(prog)
        print(f"\nIngen forbindelse - stopper. ({e})\nKør 'python3 scrape.py' igen for at fortsætte.")
        sys.exit(2)
    except KeyboardInterrupt:
        save_db(db, total_pages)
        save_progress(prog)
        print("\nAfbrudt - fremdrift gemt. Kør 'python3 scrape.py' igen for at fortsætte.")
        sys.exit(130)

    save_db(db, total_pages)
    save_progress(prog)
    print(f"Færdig. {len(db)} blade i {DATA_FILE.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
