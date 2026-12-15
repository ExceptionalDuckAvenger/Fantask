# Upload af thumbnails til Supabase Storage

Uploader de komprimerede thumbnails (se [../komprimering/](../komprimering/)) til en offentlig bucket i Supabase Storage, så sitet ikke henter billeder fra fantask.dk.

## Forudsætninger

- En offentlig bucket i Supabase, som standard med navnet `thumbs` (Storage → New bucket → Public).
- `.env` i roden af repoet med `PUBLIC_SUPABASE_URL` og `SUPABASE_SECRET_KEY`.
- WebP-filerne i `process/fantask-data/images/thumbs-webp/`, eller en anden mappe angivet med `--mappe`.

## Brug

Kør fra roden af repoet:

```bash
node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs --dry-run   # tjek at alle filer findes
node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs --limit 5   # test med 5 billeder
node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs             # upload alle
```

Derefter køres [opdater-urls.sql](opdater-urls.sql) i SQL Editor, og sitet bygges igen. Koden i Astro skal ikke ændres, fordi den bruger `cover_thumb_url`.

## Sådan virker det

- Kun blade med `image_status = 'ok'` uploades (34.363). De 80 pladsholderbilleder springes over.
- Hvert billede får stien `thumbs/<id>.webp` og cache-headeren `max-age=31536000` (et år).
- Der uploades 10 billeder ad gangen. En fejlet upload prøves op til 3 gange.
- Uploaden er en upsert, så scriptet kan køres igen, hvis det bliver afbrudt.
- Ingen eksterne pakker, kun Node 20+.
