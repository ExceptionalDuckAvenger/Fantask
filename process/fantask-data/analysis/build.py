#!/usr/bin/env python3
"""
Analyse + normalisering af data/comics.json.

Kræver at analysis/image_fingerprints.py er kørt først (laver data/image_check.json).

Output:
    data/db/publishers.json   udgivere (med evt. moderforlag)
    data/db/series.json       serier (Fantasks serie-id)
    data/db/creators.json     personer (forfattere og tegnere/hovedkreatører)
    data/db/comics.json       blade med referencer til ovenstående
    data/analysis/stats.json  nøgletal til rapporten

Kør:  python3 analysis/build.py
"""
import json
import re
import statistics as st
import unicodedata
from collections import Counter, defaultdict
from os.path import commonprefix
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "comics.json"
IMG_CHECK = ROOT / "data" / "image_check.json"
DB = ROOT / "data" / "db"
OUT = ROOT / "data" / "analysis"

PLACEHOLDER_DIST = 5.0      # afstand til 'billede mangler'-billedet (0 = identisk; næste rigtige cover ligger > 40)
YEAR_FLOOR = 1995           # Fantask registrerer alt ældre som 1995
STATUS_PRICE = 9999.99      # pris brugt til statusposter


def slugify(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def parse_writers(desc):
    m = re.search(r"Skrevet af (.+?)(?: Udgivet af|$)", desc)
    if not m:
        return []
    txt = m.group(1)
    # navnet slutter ved første punktum der ikke er et forbogstav ("Brian K. Vaughan" skal holdes samlet)
    txt = re.split(r"(?<=[a-zæøåé]{2})\.(?:\s|$)|•", txt)[0]
    out = []
    for n in re.split(r",| og | & | and ", txt):
        n = n.strip(" .'\"´`")
        if n and len(n.split()) <= 4 and not any(ch.isdigit() for ch in n):
            out.append(n)
    return out


# Navne der ikke fanges af stavefejl-sammenlægningen
MANUAL_ALIASES = {
    "Gaiman": "Neil Gaiman",
    "JohnArcudi": "John Arcudi",
    "J.Michael Straczynski": "J. Michael Straczynski",
    "Joe E. Lansdale": "Joe R. Lansdale",
    "Bob Willingham": "Bill Willingham",
    "Douglas Rushkofff": "Douglas Rushkoff",
}


def build_name_map(counts, protected=()):
    """Slå næsten-ens navne sammen (stavefejl) til den hyppigste stavemåde.
    counts: Counter navn -> antal. protected: navne der aldrig slås sammen indbyrdes
    (fx to tegnere med hver sit Fantask-id)."""
    import difflib
    canon = {}
    names = [n for n, _ in counts.most_common()]
    keep = []
    for n in names:
        target = MANUAL_ALIASES.get(n)
        if target is None:
            key = slugify(n)
            for k in keep:
                if slugify(k) == key:
                    target = k
                    break
        if target is None:
            for k in keep:
                if n in protected and k in protected:
                    continue
                if n.split()[-1][:1].lower() != k.split()[-1][:1].lower():
                    continue  # efternavn skal starte ens
                if difflib.SequenceMatcher(None, n.lower(), k.lower()).ratio() >= 0.88:
                    target = k
                    break
        if target is None:
            keep.append(n)
            canon[n] = n
        else:
            canon[n] = canon.get(target, target)
    return canon


def parse_status(c):
    t = c["title"].upper()
    if "IKKE UDKOM" in t:
        return "not_released"
    if "LAGERF" in t and "IKKE" in t:
        return "not_stocked"
    return "available"


def parse_extras(desc):
    """Historietitel og 'del x af y' fra beskrivelsen, hvis de findes."""
    pre = desc.split("Udgivet af")[0]
    pre = re.sub(r"Skrevet af .*", "", pre).strip()
    story = re.match(r'^"([^"]+)"', pre)
    part = re.search(r"(\d+)\s+af\s+(\d+)", pre)
    return {
        "story_title": story.group(1) if story else None,
        "part": int(part.group(1)) if part else None,
        "part_of": int(part.group(2)) if part else None,
    }


def series_display_name(names):
    """Fantask lægger nogle gange undertitler i serienavnet (one-shots). Find fællesnavnet."""
    common, n = names.most_common(1)[0]
    if n > 1 or len(names) == 1:
        return common
    prefix = commonprefix(list(names)).rstrip(" :#-(")
    return prefix if len(prefix) >= 3 else common


def main():
    raw = json.loads(SRC.read_text(encoding="utf-8"))["comics"]
    img = json.loads(IMG_CHECK.read_text()) if IMG_CHECK.exists() else {}
    DB.mkdir(parents=True, exist_ok=True)
    OUT.mkdir(parents=True, exist_ok=True)

    # ---------- udgivere ----------
    pub_counts = Counter(c["publisher"] for c in raw)
    publishers = {}
    for name in pub_counts:
        parent = name.split(" - ")[0].strip() if " - " in name else None
        publishers[name] = {"id": slugify(name), "name": name, "parent_name": parent}
    # sørg for at moderforlag findes som egen række
    for p in list(publishers.values()):
        if p["parent_name"] and p["parent_name"] not in publishers:
            publishers[p["parent_name"]] = {"id": slugify(p["parent_name"]), "name": p["parent_name"], "parent_name": None}
    for p in publishers.values():
        p["parent_id"] = publishers[p["parent_name"]]["id"] if p["parent_name"] else None

    # ---------- personer ----------
    people = {}  # navn -> record

    def person(name):
        if name not in people:
            people[name] = {"id": slugify(name), "name": name, "fantask_author_id": None,
                            "roles": set(), "comic_count": 0}
        return people[name]

    # ---------- navne: tæl og ryd op ----------
    name_counts = Counter()
    artist_names = set()
    for c in raw:
        for n in c.get("creators") or []:
            name_counts[n.strip(" '\"")] += 1
            artist_names.add(n.strip(" '\""))
        for n in parse_writers(c["description_raw"]):
            name_counts[n] += 1
    name_map = build_name_map(name_counts, protected=artist_names)
    aliases = defaultdict(set)
    for n, cn in name_map.items():
        if n != cn:
            aliases[cn].add(n)

    # ---------- blade ----------
    comics = []
    series_names = defaultdict(Counter)
    for c in raw:
        status = parse_status(c)
        rec_img = img.get(str(c["id"]))
        if not rec_img:
            image_status = "missing"
        elif rec_img.get("dist", 99) <= PLACEHOLDER_DIST:
            image_status = "placeholder"
        else:
            image_status = "ok"
        refs = []
        for n in c.get("creators") or []:
            p = person(name_map[n.strip(" '\"")])
            p["fantask_author_id"] = c["author_id"]
            p["roles"].add("artist")
            refs.append({"creator_id": p["id"], "role": "artist"})
        for n in parse_writers(c["description_raw"]):
            p = person(name_map[n])
            p["roles"].add("writer")
            refs.append({"creator_id": p["id"], "role": "writer"})
        refs = [dict(t) for t in dict.fromkeys(tuple(r.items()) for r in refs)]
        series_names[c["series_id"]][c["series"]] += 1
        comics.append({
            "id": c["id"],
            "title": c["title"],
            "series_id": c["series_id"],
            "issue": c["issue"],
            "publisher_id": publishers[c["publisher"]]["id"],
            "year": c["year"],
            "year_is_floor": c["year"] == YEAR_FLOOR,   # True = '1995 eller tidligere'
            "price_dkk": None if status != "available" else c["price_dkk"],
            "status": status,
            **parse_extras(c["description_raw"]),
            "creators": refs,
            "image_status": image_status,
            "image_thumb": c.get("image_thumb") if image_status != "missing" else None,
            "cover_thumb_url": c["cover_thumb_url"],
            "cover_large_url": c.get("cover_large_url"),
            "url": c["url"],
            "description_raw": c["description_raw"],
        })

    for p in people.values():
        p["comic_count"] = sum(1 for cm in comics for r in cm["creators"] if r["creator_id"] == p["id"])

    # ---------- serier ----------
    by_series = defaultdict(list)
    for cm in comics:
        by_series[cm["series_id"]].append(cm)
    series = []
    for sid, items in by_series.items():
        pubs = Counter(i["publisher_id"] for i in items)
        yrs = [i["year"] for i in items]
        series.append({
            "id": sid,
            "name": series_display_name(series_names[sid]),
            "name_variants": sorted(series_names[sid]) if len(series_names[sid]) > 1 else [],
            "publisher_id": pubs.most_common(1)[0][0],
            "publisher_ids": sorted(pubs),
            "year_first": min(yrs),
            "year_last": max(yrs),
            "comic_count": len(items),
            "fantask_url": f"https://www.fantask.dk/browse.asp?category=comics&sid={sid}",
        })
    series.sort(key=lambda s: s["name"].lower())

    # tæl pr. udgiver
    for p in publishers.values():
        own = [cm for cm in comics if cm["publisher_id"] == p["id"]]
        p["comic_count"] = len(own)
        p["series_count"] = len({cm["series_id"] for cm in own})
        p["year_first"] = min((cm["year"] for cm in own), default=None)
        p["year_last"] = max((cm["year"] for cm in own), default=None)
        del p["parent_name"]

    creators = sorted(({**p, "roles": sorted(p["roles"]), "aliases": sorted(aliases.get(p["name"], []))} for p in people.values()),
                      key=lambda p: -p["comic_count"])

    def dump(name, obj):
        (DB / name).write_text(json.dumps(obj, ensure_ascii=False, indent=2), encoding="utf-8")

    dump("publishers.json", sorted(publishers.values(), key=lambda p: -p["comic_count"]))
    dump("series.json", series)
    dump("creators.json", creators)
    dump("comics.json", comics)

    # ---------- statistik ----------
    avail = [cm for cm in comics if cm["status"] == "available"]
    prices = [cm["price_dkk"] for cm in avail]
    years = sorted({cm["year"] for cm in comics})
    per_year = []
    for y in years:
        yc = [cm for cm in comics if cm["year"] == y]
        yp = [cm["price_dkk"] for cm in yc if cm["price_dkk"] is not None]
        per_year.append({
            "year": y,
            "comics": len(yc),
            "publishers": len({cm["publisher_id"] for cm in yc}),
            "parent_publishers": len({publishers_by_id(publishers)[cm["publisher_id"]]["parent_id"] or cm["publisher_id"] for cm in yc}),
            "series": len({cm["series_id"] for cm in yc}),
            "price_median": st.median(yp) if yp else None,
            "price_mean": round(st.mean(yp), 2) if yp else None,
            "price_p25": st.quantiles(yp, n=4)[0] if len(yp) > 3 else None,
            "price_p75": st.quantiles(yp, n=4)[2] if len(yp) > 3 else None,
        })
    top = sorted(avail, key=lambda c: -c["price_dkk"])
    bottom = sorted(avail, key=lambda c: c["price_dkk"])
    parent_ids = {p["parent_id"] or p["id"] for p in publishers.values() if p["comic_count"]}
    stats = {
        "comics_total": len(comics),
        "comics_available": len(avail),
        "status_counts": Counter(cm["status"] for cm in comics),
        "year_min": min(years), "year_max": max(years),
        "comics_year_floor": sum(cm["year_is_floor"] for cm in comics),
        "comics_before_floor": sum(cm["year"] < YEAR_FLOOR for cm in comics),
        "publishers": sum(1 for p in publishers.values() if p["comic_count"]),
        "parent_publishers": len(parent_ids),
        "series": len(series),
        "series_name_variants": sum(1 for s in series if s["name_variants"]),
        "creators": len(creators),
        "artists": sum("artist" in p["roles"] for p in creators),
        "writers": sum("writer" in p["roles"] for p in creators),
        "comics_with_artist": sum(any(r["role"] == "artist" for r in cm["creators"]) for cm in comics),
        "comics_with_writer": sum(any(r["role"] == "writer" for r in cm["creators"]) for cm in comics),
        "comics_with_any_creator": sum(bool(cm["creators"]) for cm in comics),
        "image_status": Counter(cm["image_status"] for cm in comics),
        "price": {
            "min": min(prices), "max": max(prices),
            "mean": round(st.mean(prices), 2), "median": st.median(prices),
            "tiers": Counter(prices).most_common(12),
            "top10": [{k: c[k] for k in ("id", "title", "price_dkk", "year")} for c in top[:10]],
            "bottom10": [{k: c[k] for k in ("id", "title", "price_dkk", "year")} for c in bottom[:10]],
        },
        "top_publishers": [{k: p[k] for k in ("name", "comic_count", "series_count", "year_first", "year_last")}
                           for p in sorted(publishers.values(), key=lambda p: -p["comic_count"])[:15]],
        "top_series": [{k: s[k] for k in ("name", "comic_count", "year_first", "year_last")}
                       for s in sorted(series, key=lambda s: -s["comic_count"])[:15]],
        "top_artists": [{k: p[k] for k in ("name", "comic_count")} for p in creators if "artist" in p["roles"]][:10],
        "top_writers": sorted(({"name": p["name"], "comic_count": sum(1 for cm in comics for r in cm["creators"] if r["creator_id"] == p["id"] and r["role"] == "writer")}
                               for p in creators if "writer" in p["roles"]), key=lambda x: -x["comic_count"])[:10],
        "per_year": per_year,
    }
    (OUT / "stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in stats.items() if k not in ("per_year", "price", "top_publishers", "top_series", "top_artists", "top_writers")},
                     ensure_ascii=False, indent=1))


_pub_by_id = None
def publishers_by_id(publishers):
    global _pub_by_id
    if _pub_by_id is None:
        _pub_by_id = {p["id"]: p for p in publishers.values()}
    return _pub_by_id


if __name__ == "__main__":
    main()
