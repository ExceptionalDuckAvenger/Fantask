#!/usr/bin/env node
/**
 * Uploader de komprimerede thumbnails (WebP) til en offentlig bucket i Supabase Storage.
 *
 *   node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs --dry-run     # tjek, send intet
 *   node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs --limit 5     # test med 5 billeder
 *   node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs               # upload alle
 *
 * Valgfrit: --mappe <sti> (standard images/thumbs-webp) og --bucket <navn> (standard thumbs).
 *
 * Køres fra roden af repoet. Kræver i .env:
 *   PUBLIC_SUPABASE_URL   fx https://abcd1234.supabase.co
 *   SUPABASE_SECRET_KEY   den hemmelige nøgle (sb_secret_... eller den gamle service_role-nøgle)
 *
 * Kun blade med image_status "ok" i data/db/comics.json uploades, så pladsholderbilleder
 * ("billede mangler") ikke kommer med. Uploaden er en upsert: den kan køres igen uden fejl.
 * Bruger Supabases REST-API direkte, så der skal ikke installeres pakker (Node 20+).
 */
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SAMTIDIGE = 10;
const FORSOEG = 3;

const args = process.argv.slice(2);
const arg = (navn, standard) => {
  const i = args.indexOf(navn);
  return i >= 0 && args[i + 1] ? args[i + 1] : standard;
};
const DRY = args.includes('--dry-run');
const LIMIT = Number(arg('--limit', 0));
const MAPPE = path.resolve(arg('--mappe', path.join(ROOT, 'images', 'thumbs-webp')));
const BUCKET = arg('--bucket', 'thumbs');

const URL_ = (process.env.PUBLIC_SUPABASE_URL || '').replace(/\/$/, '');
const KEY = process.env.SUPABASE_SECRET_KEY || '';

if (!DRY && (!URL_ || !KEY)) {
  console.error('Mangler PUBLIC_SUPABASE_URL og/eller SUPABASE_SECRET_KEY.');
  console.error('Husk --env-file=.env, fx:  node --env-file=.env process/fantask-data/upload/upload-thumbs.mjs');
  process.exit(1);
}
if (!DRY && KEY.startsWith('sb_publishable_')) {
  console.error('SUPABASE_SECRET_KEY er en publishable (offentlig) nøgle. Upload kræver den hemmelige nøgle.');
  process.exit(1);
}

function headers() {
  const h = {
    apikey: KEY,
    'Content-Type': 'image/webp',
    'Cache-Control': 'max-age=31536000', // browser og CDN må gemme billedet i et år
    'x-upsert': 'true',
  };
  // De gamle nøgler er JWT'er og skal også i Authorization. De nye (sb_secret_...) kun i apikey.
  if (KEY.startsWith('eyJ')) h.Authorization = `Bearer ${KEY}`;
  return h;
}

const vent = (ms) => new Promise((r) => setTimeout(r, ms));

async function upload(id) {
  const fil = path.join(MAPPE, `${id}.webp`);
  const data = await readFile(fil);
  for (let forsoeg = 1; ; forsoeg++) {
    const res = await fetch(`${URL_}/storage/v1/object/${BUCKET}/${id}.webp`, {
      method: 'POST',
      headers: headers(),
      body: data,
    });
    if (res.ok) return;
    const tekst = await res.text();
    // Forkert nøgle eller bucket: stop med det samme i stedet for at prøve 34.000 gange
    if (res.status === 401 || res.status === 403 || (res.status === 400 && /bucket/i.test(tekst))) {
      console.error(`\nHTTP ${res.status}: ${tekst}`);
      console.error('Tjek at SUPABASE_SECRET_KEY er den hemmelige nøgle, og at bucket\'en hedder "' + BUCKET + '".');
      process.exit(1);
    }
    if (forsoeg >= FORSOEG) throw new Error(`HTTP ${res.status}: ${tekst.slice(0, 200)}`);
    await vent(1000 * forsoeg);
  }
}

const comics = JSON.parse(await readFile(path.join(ROOT, 'data', 'db', 'comics.json'), 'utf8'));
let ids = comics.filter((c) => c.image_status === 'ok').map((c) => c.id);
if (LIMIT) ids = ids.slice(0, LIMIT);

console.log(`${ids.length} billeder fra ${path.relative(process.cwd(), MAPPE) || MAPPE} til bucket "${BUCKET}"`);
if (DRY) {
  const { access } = await import('node:fs/promises');
  let mangler = 0;
  for (const id of ids) await access(path.join(MAPPE, `${id}.webp`)).catch(() => mangler++);
  console.log(`(dry-run, intet sendt) ${ids.length - mangler} filer fundet, ${mangler} mangler`);
  process.exit(mangler ? 1 : 0);
}

let i = 0;
let faerdige = 0;
const fejl = [];
const start = Date.now();

async function arbejder() {
  while (i < ids.length) {
    const id = ids[i++];
    try {
      await upload(id);
    } catch (e) {
      fejl.push(`${id}: ${e.message}`);
    }
    if (++faerdige % 500 === 0 || faerdige === ids.length) {
      const sek = (Date.now() - start) / 1000;
      process.stdout.write(`\r${faerdige}/${ids.length}  (${fejl.length} fejl, ${sek.toFixed(0)} s)`);
    }
  }
}

await Promise.all(Array.from({ length: SAMTIDIGE }, arbejder));
console.log(`\nFærdig: ${ids.length - fejl.length} uploadet, ${fejl.length} fejl`);
if (fejl.length) {
  console.log(fejl.slice(0, 20).join('\n'));
  console.log('Kør scriptet igen for at prøve de fejlede (allerede uploadede overskrives bare).');
  process.exit(1);
}
console.log(`Offentlig URL, fx: ${URL_}/storage/v1/object/public/${BUCKET}/${ids[0]}.webp`);
console.log('Næste trin: kør upload/opdater-urls.sql i SQL Editor, og byg sitet igen.');
