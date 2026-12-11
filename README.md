# Fantask

Eksamensprojekt (2. semester): et website for Fantask bygget med Astro, HTML, CSS og JavaScript. Data hentes fra Supabase, og sitet deployes på Netlify.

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

## Mappestruktur

```
src/pages/        sider (hver .astro-fil bliver til en URL)
src/layouts/      fælles skabelon (<head>, header, footer)
src/components/   genbrugelige komponenter
src/styles/       global CSS (mobile first)
src/lib/          hjælpefunktioner, fx hentning fra Supabase
public/           statiske filer (billeder, favicon osv.)
astro.config.mjs  konfiguration af Astro
netlify.toml      build-indstillinger til Netlify
```

## Principper

- **Mobile first:** CSS skrives til mobil først. `@media (min-width: ...)` tilføjer layout til tablet (768px) og desktop (1024px).
- **Layout:** flexbox til header/navigation, grid til lister af kort.
- **Lav page weight:** Astro bygger ren HTML. Supabase hentes med `fetch` i stedet for et ekstra bibliotek, og billeder loades med `loading="lazy"`.

## Supabase

`src/lib/supabase.js` har funktionen `hentData(tabel, query)`, som henter fra Supabases REST-API. Data hentes, når sitet bygges, så siden ikke skal vente på databasen, når en bruger åbner den.

Opsætning af databasen er beskrevet i `importdata.md`.

## Git-workflow

- `main` – stabil version, som Netlify deployer
- `develop` – samlet udviklingsgren
- Nye features laves på en gren fra `develop`, fx `feature/forside`, og merges tilbage via pull request.
