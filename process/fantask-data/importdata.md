# Import af data til Supabase

Denne vejledning sætter en Supabase-database op og fylder den med Fantasks blad-arkiv: 34.505 blade, 7.411 serier, 253 udgivere, 398 kreatører og 99 figurer/hold/licenser/events.

Det tager cirka 15 minutter. Selve importen tager et par minutter.

## Det skal du bruge

- En gratis konto på [supabase.com](https://supabase.com)
- Node.js 20 eller nyere (`node --version`)
- Mappen `fantask-data/` lagt i roden af repoet (med `data/db/`, de fem JSON-filer)

Der skal ikke installeres npm-pakker. Importscriptet bruger Supabases REST-API direkte.

## Filerne

| Fil | Hvad den gør |
| --- | --- |
| `fantask-data/supabase/schema.sql` | Opretter tabellerne, indeks og adgangsregler |
| `fantask-data/scripts/import.mjs` | Læser `fantask-data/data/db/*.json` og sender data til Supabase |
| `fantask-data/.env.example` | Skabelon til dine nøgler |
| `.env` (i roden af repoet) | Dine rigtige nøgler. Laves af dig og må aldrig i git |

## 1. Opret et Supabase-projekt

1. Log ind på [supabase.com/dashboard](https://supabase.com/dashboard) og klik **New project**.
2. Giv projektet et navn, fx `fantask-arkiv`.
3. Vælg et stærkt databasepassword og gem det i din password manager. Det bruges ikke af importen, men du skal bruge det, hvis du senere vil forbinde direkte til databasen.
4. Vælg en region i EU, fx **Frankfurt (eu-central-1)**.
5. Klik **Create new project** og vent et par minutter, mens projektet starter.

## 2. Find URL og nøgler

Projektet har to slags nøgler:

| Nøgle | Bruges af | Må den være offentlig? |
| --- | --- | --- |
| **Publishable** (ny: `sb_publishable_...`, gammel: `anon`) | Sitet (Astro) til at læse data | Ja. Adgangsreglerne i databasen tillader kun læsning |
| **Secret** (ny: `sb_secret_...`, gammel: `service_role`) | Kun importscriptet | **Nej.** Den går uden om alle adgangsregler |

Du finder dem i dashboardet under **Project Settings → API Keys**. Projektets URL står under **Project Settings → Data API** og ser sådan ud: `https://abcd1234.supabase.co`. Den står også i **Connect**-dialogen øverst på projektsiden.

Begge nøgletyper virker med scriptet. Har dit projekt kun de gamle nøgler (`anon` og `service_role`, som starter med `eyJ...`), bruger du dem.

## 3. Læg nøglerne i `.env`

`.env` skal ligge i roden af repoet, ved siden af Astros `package.json`. Kopiér skabelonen dertil:

```bash
cp fantask-data/.env.example .env
```

Findes der allerede en `.env` i repoet, så tilføj de tre linjer til den i stedet for at overskrive den.

Åbn `.env` og udfyld de tre linjer:

```dotenv
PUBLIC_SUPABASE_URL=https://abcd1234.supabase.co
PUBLIC_SUPABASE_PUBLISHABLE_KEY=sb_publishable_...
SUPABASE_SECRET_KEY=sb_secret_...
```

Navnene er valgt efter Astros regler. Variabler med `PUBLIC_` foran kan ende i browseren, så den hemmelige nøgle må **aldrig** have `PUBLIC_` foran.

`.env` står i `.gitignore`, så den kommer ikke med i git. Tjek det, før du laver dit første commit:

```bash
git check-ignore .env   # skal skrive ".env"
```

## 4. Opret tabellerne

1. I Supabase-dashboardet: åbn **SQL Editor** og klik **New query**.
2. Kopiér hele indholdet af `fantask-data/supabase/schema.sql` ind.
3. Klik **Run**.

Det opretter syv tabeller:

| Tabel | Indhold | Refererer til |
| --- | --- | --- |
| `publishers` | Udgivere | `parent_id` → moderforlag i samme tabel |
| `series` | Serier | `publisher_id` → `publishers` |
| `creators` | Forfattere og tegnere | – |
| `comics` | Blade | `series_id` → `series`, `publisher_id` → `publishers` |
| `comic_creators` | Kobling blade ↔ kreatører med rolle | `comics`, `creators` |
| `franchises` | Figurer, hold, licenser og events | – |
| `franchise_series` | Kobling franchises ↔ serier | `franchises`, `series` |

Alle tabeller får Row Level Security med én regel: alle må læse, ingen må skrive via den offentlige nøgle.

Filen kan køres igen uden at slette noget. Supabase kan vise en advarsel om "destructive operations", fordi filen fjerner og genopretter adgangsreglerne. Det er forventet.

## 5. Kør importen

Kør kommandoerne fra roden af repoet, hvor `.env` ligger. Kør først en prøve, der tjekker data uden at sende noget:

```bash
node --env-file=.env fantask-data/scripts/import.mjs --dry-run
```

Kør så den rigtige import:

```bash
node --env-file=.env fantask-data/scripts/import.mjs
```

Du skal se noget i stil med:

```
Importerer til https://abcd1234.supabase.co

publishers           234 rækker . ok
publishers            19 rækker . ok
series              7411 rækker ............... ok
creators             398 rækker . ok
comics             34505 rækker ...................................................................... ok
comic_creators      4016 rækker ......... ok
franchises            99 rækker . ok
franchise_series    2981 rækker ...... ok

Færdig.
```

Udgivere importeres i to omgange: først moderforlagene, derefter dem, der peger på et moderforlag.

Importen er en *upsert*. Den kan køres igen, fx efter et nyt scrape, og den opdaterer eksisterende rækker i stedet for at lave dubletter.

Vil du kun importere enkelte tabeller:

```bash
node --env-file=.env fantask-data/scripts/import.mjs --only comics,comic_creators
```

## 6. Tjek at data er kommet ind

Kør i **SQL Editor**:

```sql
select 'publishers' as tabel, count(*) from publishers
union all select 'series', count(*) from series
union all select 'creators', count(*) from creators
union all select 'comics', count(*) from comics
union all select 'comic_creators', count(*) from comic_creators
union all select 'franchises', count(*) from franchises
union all select 'franchise_series', count(*) from franchise_series;
```

| Tabel | Forventet antal |
| --- | --- |
| publishers | 253 |
| series | 7.411 |
| creators | 398 |
| comics | 34.505 |
| comic_creators | 4.016 |
| franchises | 99 |
| franchise_series | 2.981 |

En stikprøve, der viser, at referencerne virker:

```sql
select c.title, s.name as serie, p.name as udgiver, moder.name as moderforlag
from comics c
join series s on s.id = c.series_id
join publishers p on p.id = c.publisher_id
left join publishers moder on moder.id = p.parent_id
where c.id = 53451;
-- 100 % nr. 4. | 100 % | DC - Vertigo | DC
```

## Fejlfinding

| Fejl | Årsag og løsning |
| --- | --- |
| `Mangler PUBLIC_SUPABASE_URL og/eller SUPABASE_SECRET_KEY` | `.env` mangler, er tom, eller du glemte `--env-file=.env` |
| `HTTP 404` | Tabellerne findes ikke. Kør `fantask-data/supabase/schema.sql` først (trin 4) |
| `HTTP 401` eller `403` | Forkert nøgle. Importen kræver den **hemmelige** nøgle, ikke den publishable |
| `violates foreign key constraint` | En tabel er importeret før den, den peger på. Kør hele importen uden `--only` |
| `node: bad option: --env-file` | Node er for gammel. Opdatér til version 20 eller nyere |

## Start forfra

Vil du tømme databasen og importere igen, så kør i **SQL Editor**:

```sql
truncate franchise_series, franchises, comic_creators, comics, creators, series, publishers;
```

Kør derefter importen igen (trin 5).

## Hvad mangler

- **Billeder:** tabellen `comics` har Fantasks billed-URL'er (`cover_thumb_url`, `cover_large_url`) og `image_status`. Thumbnails er ikke med i repoet. Om sitet skal bruge Fantasks URL'er direkte eller have billederne i Supabase Storage, er en senere beslutning.
- **Søgning:** der er indeks til opslag på serie, udgiver og år, men ikke til fritekstsøgning i titler. Det kan tilføjes, når sitet skal have en søgefunktion.
