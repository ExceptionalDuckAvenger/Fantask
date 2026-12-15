# fantask-data

Scripts og data til Fantasks blad-arkiv: scraping af fantask.dk, analyse, opdeling i tabeller og import til Supabase.

Mappen er selvstændig. Læg den i roden af repoet, så virker alle scripts uden ændringer, fordi de finder deres datafiler relativt til deres egen placering.

## Indhold

```
fantask-data/
├── README.md               denne fil
├── importdata.md           vejledning: opret Supabase, nøgler i .env, import
├── .env.example            skabelon til Supabase-nøgler (kopieres til .env i repo-roden)
├── requirements.txt        Python-pakker til billedanalysen (Pillow)
├── scrape.py               1. henter arkivet fra fantask.dk
├── analysis/
│   ├── image_fingerprints.py   2. finder "billede mangler"-pladsholdere
│   ├── build.py                3. analyse + opdeling i udgivere, serier, kreatører, blade
│   ├── franchises.py           4. finder figurer, hold, licenser og events i serienavnene
│   └── image_quality.py        (valgfri) måler billedkvalitet over år
├── scripts/
│   └── import.mjs          5. importerer data/db/*.json til Supabase
├── supabase/
│   └── schema.sql          tabeller, indeks og adgangsregler
└── data/
    ├── comics.json         råt scrape (34.505 blade)
    ├── progress.json       hvilke sider scrapet er nået igennem
    ├── image_check.json    resultat af trin 2
    ├── db/                 færdige tabeller, klar til import
    └── analysis/           nøgletal fra analyserne
```

## Kom i gang

Data er allerede hentet og behandlet. For at fylde databasen skal du kun bruge **trin 5**. Følg [importdata.md](importdata.md).

Trin 1–4 skal kun køres, hvis data skal hentes eller behandles forfra.

## Hele kæden

Alle kommandoer køres fra roden af repoet.

| Trin | Kommando | Kræver | Tid |
| --- | --- | --- | --- |
| 1. Scrape | `python3 fantask-data/scrape.py` | Python 3.10+ | ca. 20 timer, kan genoptages |
| 2. Pladsholdere | `.venv/bin/python fantask-data/analysis/image_fingerprints.py` | Pillow, thumbnails fra trin 1 | under 1 min |
| 3. Tabeller | `python3 fantask-data/analysis/build.py` | – | få sekunder |
| 4. Franchises | `python3 fantask-data/analysis/franchises.py` | – | få sekunder |
| 5. Import | `node --env-file=.env fantask-data/scripts/import.mjs` | Node 20+, Supabase | et par minutter |

Pillow installeres i et virtuelt miljø:

```bash
python3 -m venv .venv
.venv/bin/pip install -r fantask-data/requirements.txt
```

På Windows hedder stien `.venv\Scripts\python` i stedet for `.venv/bin/python`.

`scrape.py --status` viser, hvor langt et scrape er nået. Scriptet gemmer efter hver side og fortsætter, hvor det slap, når det startes igen.

## Ikke med i mappen

- **Thumbnails** (`images/thumbs/`, ca. 700 MB) hører ikke hjemme i git. De hentes af trin 1, og billed-URL'erne ligger i databasen.
- **`.env`** med de rigtige nøgler. Den laves ud fra `.env.example` og må aldrig committes.

## Tilføj til repoet

1. Kopiér mappen `fantask-data/` til roden af repoet.
2. Tilføj disse linjer til repoets `.gitignore`, hvis de ikke allerede er der:

   ```gitignore
   .env
   .venv/
   fantask-data/images/
   ```

3. Commit på en feature-branch og lav en pull request til main:

   ```bash
   git checkout -b feature/fantask-data
   git add fantask-data .gitignore
   git status            # tjek at .env IKKE står på listen
   git commit -m "Tilføj scraping, analyse og Supabase-import af Fantask-arkivet"
   git push -u origin feature/fantask-data
   ```

Data fylder 63 MB. Den største fil er 28 MB og ligger dermed under GitHubs grænse på 100 MB pr. fil.
