# Fantask – Arkivet

Eksamensprojekt (2. semester): *Arkivet*, en ny måde at gå på opdagelse i Fantasks amerikanske blade. Bygget med Astro, HTML, CSS og JavaScript. Data hentes fra Supabase, og sitet deployes på Netlify.

Resten af Fantask-sitet (forside, menupunkter, kasse) er kun dummies.

Design: [Figma](https://www.figma.com/design/lwRGWnrIjXRRhUjxnaUQq1/Design-2-Semester-Eksamen?node-id=19-181)

## Kom i gang

```bash
npm install
cp .env.example .env   # udfyld med Supabase-nøgler
npm run dev            # starter udviklingsserver på http://localhost:4321
```

| Kommando | Hvad den gør |
| --- | --- |
| `npm run dev` | Starter udviklingsserveren |
| `npm run build` | Bygger det færdige site til `dist/` |
| `npm run preview` | Viser det byggede site lokalt |

## Sider

| URL | Indhold |
| --- | --- |
| `/` | Forside (dummy) med link til arkivet |
| `/arkiv/` | De 6 største figurer/hold/franchises og de 6 største udgivere |
| `/arkiv/franchises/` | Alle figurer, hold, licenser og events |
| `/arkiv/franchises/spider-man/` | Én franchise: kort for hver serie |
| `/arkiv/udgivere/` | Alle udgivere |
| `/arkiv/marvel/` | Én udgiver: de 6 største franchises og serier |
| `/arkiv/marvel/franchises/` | Alle franchises hos udgiveren |
| `/arkiv/marvel/serier/` | Alle serier hos udgiveren (tekstliste) |
| `/arkiv/marvel/1265/` | Én serie: én række pr. år, sorteret efter nummer. Klik åbner en modal |
| `/soeg/?q=batman` | Søgning: figurer/hold/franchises, serier og blade, 6 af hver. `&type=serier&side=2` viser kun én type, 24 pr. side |
| `/kassen/` | Kasse (dummy) |

## Kort og collager

Udgivere, franchises og serier vises som kort (`src/components/Kort.astro`) med navn, antal blade, antal serier, årstalsspænd og udgivere. Øverst på deres egne sider vises det samme kort i stor udgave.

Kortets billede er en collage (`src/components/Collage.astro`) af forsider fra det, kortet dækker:

- Helst 6x2 forsider. Er der ikke nok, bruges 3x1, 2x1 eller 1 forside. Collagen har altid formatet 2:1.
- Forsiderne fordeles ligeligt over årstalsrækken: den første er fra det første år, den sidste fra det sidste år. Ældste står øverst til venstre, nyeste nederst til højre.
- Hvilket blad der vælges inden for et år, er tilfældigt og afgøres, når sitet bygges (`lavCollage()` i `src/lib/arkiv.js`).
- En svag sort vignette (`box-shadow: inset`) samler billederne.

## Mappestruktur

```
src/pages/                       sider (hver .astro-fil bliver til en URL)
src/pages/arkiv/[udgiver]/       [udgiver] og [serie] er dynamiske: én side pr. udgiver/serie
src/layouts/Layout.astro         fælles skabelon (<head>, header, footer)
src/components/                  Header (menu), Kurv, BladModal, BladRaekke (scroll-pile), Kort, Collage, Brodkrumme, Footer
src/lib/supabase.js              hentData() og hentAlle() – fetch mod Supabases REST-API
src/lib/arkiv.js                 henter alt arkivdata, laver collager og data til kort
src/scripts/                     al JavaScript, der kører i browseren:
  header.js                      søgefeltet på mobil og burger-menuen
  kurv.js                        kurven (gemmes i localStorage)
  kurv-panel.js                  kurv-ikonet med tæller og udfoldeligt panel
  blad-modal.js                  modalen på seriesiden
  blad-raekke.js                 scroll-pilene på seriens rækker
  soeg.js                        søgningen (henter fra Supabase i browseren)
src/styles/global.css            al CSS, mobile first, delt op i sektioner
assets/                          SVG-grafik fra Fantask (logo, raket m.fl.), importeres i komponenterne
public/                          statiske filer (favicon, pladsholderbillede)
process/fantask-data/            de indledende øvelser: scraping, analyse, datagrundlag og import til Supabase
```

## Principper

- **Mobile first:** CSS skrives til mobil først. `@media (min-width: ...)` tilføjer layout til tablet (768px) og desktop (1024px).
- **Layout:** flexbox til header/navigation, grid til lister af kort.
- **Lav page weight:** Astro bygger ren HTML. Supabase hentes med `fetch` i stedet for et ekstra bibliotek, og billeder loades med `loading="lazy"`.
- **Billeder:** De små forsider ligger som WebP i Supabase Storage (bucket `thumbs`, `<id>.webp`) og fylder ca. 9,5 KB i snit mod ca. 20 KB for Fantasks JPG'er. De sendes med cache i et år. Kun det store billede i modalen hentes fra fantask.dk. Se `process/fantask-data/komprimering/` og `process/fantask-data/upload/`.

## Supabase

Data hentes på to måder:

1. **Når sitet bygges:** `getStaticPaths` henter alle udgivere, serier og blade og laver en statisk HTML-side pr. udgiver og serie (ca. 8.300 sider). Siderne loader derfor hurtigt og bruger næsten intet JavaScript.
2. **I browseren:** når man åbner et blad i modalen, hentes forfattere/tegnere og relaterede serier (samme figur, hold, licens eller event) direkte fra Supabase.
3. **Søgning:** søgesiden spørger Supabase direkte med `ilike` (indeholder teksten, uanset store/små bogstaver). Det samlede antal resultater kommer med headeren `Prefer: count=exact` og bruges til "Se alle" og sider. Søgningen gemmes i URL'en med `history.pushState`, så siden ikke genindlæses, men tilbage-knappen virker.

Nye data i Supabase kommer først med på de statiske sider, når sitet bygges igen.

Opsætning af databasen er beskrevet i `process/fantask-data/importdata.md`.

## Menu og kurv

- **Menu:** burger-menu på mobil og tablet, faneblade fra 1024px. Kun "Arkivet" virker.
- **Kurv:** ikon med tæller i headeren. Klik folder kurven ud. "Til kassen" går til en dummy-side.

## Git-workflow

- `main` – stabil version, som Netlify deployer
- `develop` – samlet udviklingsgren
- Nye features laves på en gren fra `develop`, fx `feature/forside`, og merges tilbage via pull request.
