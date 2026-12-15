#!/usr/bin/env python3
"""
Finder figurer, hold, licenser og events i serienavnene og knytter serierne til dem.

    .venv/bin/python analysis/franchises.py

Output:
    data/db/franchises.json          én række pr. figur/hold/licens/event, med serie-id'er
    data/analysis/franchise_stats.json

En serie kan høre til flere (fx "Superman/Batman" eller "Avengers vs. X-Men").
Listen er kurateret i hånden ud fra de navne der går igen i flest serier.
"""
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# (navn, type, univers, [mønstre]) - mønstre er regex der matches som hele ord, uden store/små bogstaver.
# type: figur | hold | licens | event
ENTRIES = [
    # ---------- Marvel: figurer ----------
    ("Spider-Man", "figur", "Spider-Man", [r"spider-?man", r"spectacular spider", r"web of spider"]),
    ("Spider-Woman / Spider-Girl / Spider-Gwen", "figur", "Spider-Man", [r"spider-woman", r"spider-girl", r"spider-gwen", r"spider-verse"]),
    ("Venom", "figur", "Spider-Man", [r"venom"]),
    ("Wolverine", "figur", "X-Men", [r"wolverine"]),
    ("Deadpool", "figur", "X-Men", [r"deadpool"]),
    ("Cable", "figur", "X-Men", [r"cable"]),
    ("Hulk", "figur", "Hulk", [r"(?<!she-)hulk"]),
    ("She-Hulk", "figur", "Hulk", [r"she-hulk"]),
    ("Captain America", "figur", "Avengers", [r"captain america"]),
    ("Iron Man", "figur", "Avengers", [r"iron man"]),
    ("Thor", "figur", "Avengers", [r"thor"]),
    ("Black Widow", "figur", "Avengers", [r"black widow"]),
    ("Hawkeye", "figur", "Avengers", [r"hawkeye"]),
    ("Captain Marvel / Ms. Marvel", "figur", "Avengers", [r"captain marvel", r"ms\.? marvel"]),
    ("Daredevil", "figur", "Marvel, øvrige", [r"daredevil"]),
    ("Elektra", "figur", "Marvel, øvrige", [r"elektra"]),
    ("Punisher", "figur", "Marvel, øvrige", [r"punisher"]),
    ("Ghost Rider", "figur", "Marvel, øvrige", [r"ghost rider"]),
    ("Black Panther", "figur", "Marvel, øvrige", [r"black panther"]),
    ("Doctor Strange", "figur", "Marvel, øvrige", [r"doctor strange", r"dr\.? strange"]),
    ("Silver Surfer", "figur", "Marvel, øvrige", [r"silver surfer"]),
    ("Moon Knight", "figur", "Marvel, øvrige", [r"moon knight"]),
    ("Blade", "figur", "Marvel, øvrige", [r"^blade(?! runner| of the immortal| of darkness)", r"daughter of blade", r"vs\.? blade"]),
    ("Doctor Doom", "figur", "Fantastic Four", [r"doctor doom", r"dr\.? doom"]),
    ("Nick Fury / S.H.I.E.L.D.", "figur", "Marvel, øvrige", [r"nick fury", r"s\.h\.i\.e\.l\.d"]),
    # ---------- Marvel: hold ----------
    ("X-Men", "hold", "X-Men", [r"x-men", r"x-man"]),
    ("X-Force", "hold", "X-Men", [r"x-force"]),
    ("X-Factor", "hold", "X-Men", [r"x-factor"]),
    ("New Mutants", "hold", "X-Men", [r"new mutants"]),
    ("Excalibur", "hold", "X-Men", [r"excalibur"]),
    ("Generation X", "hold", "X-Men", [r"generation x"]),
    ("Avengers", "hold", "Avengers", [r"avengers"]),
    ("Thunderbolts", "hold", "Avengers", [r"thunderbolts"]),
    ("Defenders", "hold", "Marvel, øvrige", [r"defenders"]),
    ("Guardians of the Galaxy", "hold", "Marvel, øvrige", [r"guardians of the galaxy"]),
    ("Inhumans", "hold", "Marvel, øvrige", [r"inhumans?"]),
    ("Fantastic Four", "hold", "Fantastic Four", [r"fantastic four", r"\bf\.?f\.?\b"]),
    # ---------- DC: figurer ----------
    ("Batman", "figur", "Batman", [r"batman", r"detective comics"]),
    ("Robin", "figur", "Batman", [r"robin(?! hood)"]),
    ("Nightwing", "figur", "Batman", [r"nightwing"]),
    ("Batgirl / Batwoman", "figur", "Batman", [r"batgirl", r"batwoman"]),
    ("Catwoman", "figur", "Batman", [r"catwoman"]),
    ("Joker / Harley Quinn", "figur", "Batman", [r"joker", r"harley quinn"]),
    ("Gotham (byen)", "figur", "Batman", [r"gotham"]),
    ("Azrael / Batwing", "figur", "Batman", [r"azrael", r"batwing"]),
    ("Superman", "figur", "Superman", [r"superman", r"action comics", r"man of steel"]),
    ("Supergirl / Superboy", "figur", "Superman", [r"supergirl", r"superboy"]),
    ("Steel", "figur", "Superman", [r"^steel"]),
    ("Wonder Woman", "figur", "Wonder Woman", [r"wonder woman"]),
    ("Green Lantern", "figur", "Green Lantern", [r"green lantern"]),
    ("Flash", "figur", "Flash", [r"flash(?! gordon)"]),
    ("Aquaman", "figur", "DC, øvrige", [r"aquaman"]),
    ("Green Arrow", "figur", "DC, øvrige", [r"green arrow"]),
    ("Swamp Thing", "figur", "DC, øvrige", [r"swamp thing"]),
    ("John Constantine / Hellblazer", "figur", "DC, øvrige", [r"hellblazer", r"constantine"]),
    ("Sandman", "figur", "DC, øvrige", [r"sandman"]),
    ("Lobo", "figur", "DC, øvrige", [r"lobo"]),
    ("Lucifer", "figur", "DC, øvrige", [r"lucifer"]),
    ("Captain Atom", "figur", "DC, øvrige", [r"captain atom"]),
    ("Doctor Fate", "figur", "DC, øvrige", [r"dr\.? fate", r"doctor fate"]),
    # ---------- DC: hold ----------
    ("Justice League", "hold", "Justice League", [r"justice league", r"\bjla\b"]),
    ("Justice Society", "hold", "Justice League", [r"justice society", r"\bjsa\b"]),
    ("Teen Titans / Titans", "hold", "DC, øvrige", [r"titans"]),
    ("Suicide Squad", "hold", "DC, øvrige", [r"suicide squad"]),
    ("Legion of Super-Heroes", "hold", "DC, øvrige", [r"legion of super-?heroes", r"legionnaires"]),
    # ---------- andre forlag: figurer ----------
    ("Hellboy", "figur", "Hellboy", [r"hellboy"]),
    ("B.P.R.D.", "hold", "Hellboy", [r"b\.?p\.?r\.?d"]),
    ("Abe Sapien", "figur", "Hellboy", [r"abe sapien"]),
    ("Spawn", "figur", "Spawn", [r"spawn"]),
    ("Witchblade", "figur", "Top Cow", [r"witchblade"]),
    ("The Darkness", "figur", "Top Cow", [r"^darkness", r"the darkness"]),
    ("Conan", "figur", "Conan", [r"conan"]),
    ("Red Sonja", "figur", "Conan", [r"red sonja"]),
    ("Vampirella", "figur", "Vampirella", [r"vampirella"]),
    ("Judge Dredd", "figur", "2000 AD", [r"judge dredd", r"dredd"]),
    ("Savage Dragon", "figur", "Savage Dragon", [r"savage dragon"]),
    ("Valiant-universet", "figur", "Valiant", [r"bloodshot", r"shadowman", r"eternal warrior", r"x-o manowar", r"solar,? man of the atom", r"magnus,? robot fighter", r"harbinger", r"archer (?:&|and) armstrong", r"ninjak", r"rai\b", r"timewalker", r"turok"]),
    # ---------- licenser (film, tv, legetøj) ----------
    ("Star Wars", "licens", "Star Wars", [r"star wars", r"jedi", r"darth vader", r"mandalorian"]),
    ("Star Trek", "licens", "Star Trek", [r"star trek"]),
    ("Blade Runner", "licens", "Blade Runner", [r"blade runner"]),
    ("Buffy / Angel", "licens", "Buffy", [r"buffy", r"vampire slayer", r"^angel(?! and the ape| love)", r"angel and faith", r"hellmouth"]),
    ("Aliens / Predator", "licens", "Aliens / Predator", [r"alien(?! legion| nation| fire| agenda| justice)", r"(?<!here be )aliens", r"predator"]),
    ("Transformers", "licens", "Transformers", [r"transformers"]),
    ("G.I. Joe", "licens", "G.I. Joe", [r"g\.?i\.? ?joe"]),
    ("Teenage Mutant Ninja Turtles", "licens", "TMNT", [r"ninja turtles", r"\btmnt\b"]),
    ("Godzilla", "licens", "Godzilla", [r"godzilla"]),
    ("Flash Gordon", "licens", "Flash Gordon", [r"flash gordon"]),
    ("Army of Darkness / Evil Dead", "licens", "Army of Darkness", [r"army of darkness", r"evil dead"]),
    ("The Walking Dead", "licens", "The Walking Dead", [r"walking dead"]),
    ("Disney (Anders And m.fl.)", "licens", "Disney", [r"disney", r"\$crooge", r"scrooge", r"donald duck", r"mickey mouse"]),
    ("The Simpsons", "licens", "The Simpsons", [r"simpsons?", r"bart simpson"]),
    ("Planet of the Apes", "licens", "Planet of the Apes", [r"planet of the apes"]),
    ("Terminator / Robocop", "licens", "Terminator / Robocop", [r"terminator", r"robocop"]),
    # ---------- events (store crossovers) ----------
    ("Secret Wars", "event", "Marvel-events", [r"secret wars"]),
    ("Civil War", "event", "Marvel-events", [r"civil war"]),
    ("Infinity (Gauntlet/War/...)", "event", "Marvel-events", [r"infinity (?:gauntlet|wars?|watch|countdown|warps|abyss|crusade|heist)", r"^infinity(?: -|:)", r"avengers (?:vs\. )?infinity", r"guardians of infinity"]),
    ("Crisis (Infinite/Final/...)", "event", "DC-events", [r"(?:infinite|final|dark|identity|heroes in) crisis", r"crisis on infinite earths", r"crisis aftermath", r"crisis in time"]),
    ("Knight Terrors", "event", "DC-events", [r"knight terrors"]),
    ("Future State", "event", "DC-events", [r"future state"]),
]


def norm(name):
    n = re.sub(r"\s+", " ", name)
    m = re.match(r"^(.*?), (The|A|An)\b(.*)$", n)   # "X-Men, The Uncanny" -> "The X-Men Uncanny"
    if m:
        n = f"{m.group(2)} {m.group(1)}{m.group(3)}"
    return n


def main():
    series = json.loads((ROOT / "data" / "db" / "series.json").read_text(encoding="utf-8"))
    pubs = {p["id"]: p for p in json.loads((ROOT / "data" / "db" / "publishers.json").read_text(encoding="utf-8"))}
    compiled = [(e, re.compile(r"(?<![\w-])(?:" + "|".join(e[3]) + r")(?![\w-])", re.I)) for e in ENTRIES]

    hits = defaultdict(list)
    series_tags = defaultdict(list)
    for s in series:
        texts = [norm(s["name"])] + [norm(v) for v in s.get("name_variants", [])]
        for e, rx in compiled:
            if any(rx.search(t) for t in texts):
                hits[e[0]].append(s)
                series_tags[s["id"]].append(e[0])

    out = []
    for name, typ, universe, pats in ENTRIES:
        ss = hits[name]
        pub_count = defaultdict(int)
        for s in ss:
            p = pubs.get(s["publisher_id"], {})
            pub_count[p.get("parent_id") or s["publisher_id"]] += s["comic_count"]
        out.append({
            "id": re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-"),
            "name": name, "type": typ, "universe": universe, "patterns": pats,
            "series_count": len(ss),
            "comic_count": sum(s["comic_count"] for s in ss),
            "year_first": min((s["year_first"] for s in ss), default=None),
            "year_last": max((s["year_last"] for s in ss), default=None),
            "publishers": dict(sorted(pub_count.items(), key=lambda kv: -kv[1])),
            "series_ids": sorted(s["id"] for s in ss),
        })
    (ROOT / "data" / "db" / "franchises.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")

    # univers-niveau (unikke serier, så Superman/Batman ikke tælles to gange)
    uni = defaultdict(set)
    for e in out:
        uni[e["universe"]].update(e["series_ids"])
    sid = {s["id"]: s for s in series}
    universes = sorted(({"universe": u, "series_count": len(ids), "comic_count": sum(sid[i]["comic_count"] for i in ids)}
                        for u, ids in uni.items()), key=lambda x: -x["comic_count"])
    tagged = set(series_tags)
    stats = {
        "series_total": len(series),
        "series_tagged": len(tagged),
        "comics_total": sum(s["comic_count"] for s in series),
        "comics_tagged": sum(sid[i]["comic_count"] for i in tagged),
        "multi_tagged_series": sum(1 for v in series_tags.values() if len(v) > 1),
        "universes": universes,
        "untagged_biggest": [{"name": s["name"], "comic_count": s["comic_count"]}
                             for s in sorted(series, key=lambda s: -s["comic_count"]) if s["id"] not in tagged][:40],
        "crossovers": sorted(({"name": sid[i]["name"], "tags": t, "comic_count": sid[i]["comic_count"]}
                              for i, t in series_tags.items() if len({e[2] for e in ENTRIES if e[0] in t}) > 1),
                             key=lambda x: -x["comic_count"])[:40],
    }
    (ROOT / "data" / "analysis" / "franchise_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=2), encoding="utf-8")
    for e in sorted(out, key=lambda e: -e["comic_count"]):
        print(f'{e["type"]:6} {e["name"][:34]:34} serier {e["series_count"]:4}  blade {e["comic_count"]:5}  {e["year_first"]}-{e["year_last"]}')
    print({k: v for k, v in stats.items() if k in ("series_tagged", "comics_tagged", "multi_tagged_series")})


if __name__ == "__main__":
    main()
