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
| `/arkiv/` | Oversigt over udgivere |
| `/arkiv/marvel/` | Udgiverens serier |
| `/arkiv/marvel/1265/` | Seriens blade, én række pr. år, sorteret efter nummer. Klik åbner en modal |
| `/kassen/` | Kasse (dummy) |

## Mappestruktur

```
src/pages/                       sider (hver .astro-fil bliver til en URL)
src/pages/arkiv/[udgiver]/       [udgiver] og [serie] er dynamiske: én side pr. udgiver/serie
src/layouts/Layout.astro         fælles skabelon (<head>, header, footer)
src/components/                  Header (menu), Kurv, BladModal, Brodkrumme, Footer
src/lib/supabase.js              hentData() og hentAlle() – fetch mod Supabases REST-API
src/lib/arkiv.js                 henter udgivere, serier og blade + små hjælpefunktioner
src/scripts/kurv.js              kurven (gemmes i localStorage)
src/styles/global.css            al CSS, mobile first, delt op i sektioner
public/                          statiske filer; public/thumbs/ er lokale forsidebilleder
```

## Principper

- **Mobile first:** CSS skrives til mobil først. `@media (min-width: ...)` tilføjer layout til tablet (768px) og desktop (1024px).
- **Layout:** flexbox til header/navigation, grid til lister af kort.
- **Lav page weight:** Astro bygger ren HTML. Supabase hentes med `fetch` i stedet for et ekstra bibliotek, og billeder loades med `loading="lazy"`.

## Supabase

Data hentes på to måder:

1. **Når sitet bygges:** `getStaticPaths` henter alle udgivere, serier og blade og laver en statisk HTML-side pr. udgiver og serie (ca. 7.600 sider). Siderne loader derfor hurtigt og bruger næsten intet JavaScript.
2. **I browseren:** når man åbner et blad i modalen, hentes forfattere/tegnere og relaterede serier (samme figur, hold, licens eller event) direkte fra Supabase.

Nye data i Supabase kommer først med på de statiske sider, når sitet bygges igen.

Opsætning af databasen er beskrevet i `importdata.md`.

## Menu og kurv

- **Menu:** burger-menu på mobil og tablet, faneblade fra 1024px. Kun "Arkivet" virker.
- **Kurv:** ikon med tæller i headeren. Klik folder kurven ud. "Til kassen" går til en dummy-side.

## Git-workflow

- `main` – stabil version, som Netlify deployer
- `develop` – samlet udviklingsgren
- Nye features laves på en gren fra `develop`, fx `feature/forside`, og merges tilbage via pull request.
