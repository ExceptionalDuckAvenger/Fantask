#!/usr/bin/env node
/**
 * Importerer data/db/*.json til Supabase.
 *
 *   node --env-file=.env fantask-data/scripts/import.mjs --dry-run   # tjek data, send intet
 *   node --env-file=.env fantask-data/scripts/import.mjs             # importér alt
 *   node --env-file=.env fantask-data/scripts/import.mjs --only comics,comic_creators
 *
 * Køres fra roden af repoet. Kræver i .env:
 *   PUBLIC_SUPABASE_URL   fx https://abcd1234.supabase.co
 *   SUPABASE_SECRET_KEY   den hemmelige nøgle (sb_secret_... eller den gamle service_role-nøgle)
 *
 * Bruger Supabases REST-API direkte, så der skal ikke installeres pakker (Node 20+).
 * Importen er en "upsert": den kan køres igen uden dubletter.
 */
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const BATCH = 500;

const args = process.argv.slice(2);
const DRY = args.includes('--dry-run');
const onlyArg = args.find((a) => a.startsWith('--only'));
const ONLY = onlyArg ? (onlyArg.split('=')[1] ?? args[args.indexOf(onlyArg) + 1] ?? '').split(',').filter(Boolean) : null;

const URL_ = (process.env.PUBLIC_SUPABASE_URL || process.env.SUPABASE_URL || '').replace(/\/$/, '');
const KEY = process.env.SUPABASE_SECRET_KEY || process.env.SUPABASE_SERVICE_ROLE_KEY || '';

if (!DRY && (!URL_ || !KEY)) {
  console.error('Mangler PUBLIC_SUPABASE_URL og/eller SUPABASE_SECRET_KEY. Se importdata.md.');
  console.error('Husk --env-file=.env, fx:  node --env-file=.env fantask-data/scripts/import.mjs');
  process.exit(1);
}
if (!DRY && KEY.startsWith('sb_publishable_')) {
  console.error('SUPABASE_SECRET_KEY er en publishable (offentlig) nøgle. Importen kræver den hemmelige nøgle.');
  process.exit(1);
}

async function load(name) {
  return JSON.parse(await readFile(path.join(ROOT, 'data', 'db', `${name}.json`), 'utf8'));
}

function headers() {
  const h = {
    apikey: KEY,
    'Content-Type': 'application/json',
    Prefer: 'resolution=merge-duplicates,return=minimal',
  };
  // De gamle nøgler er JWT'er og skal også i Authorization. De nye (sb_secret_...) kun i apikey.
  if (KEY.startsWith('eyJ')) h.Authorization = `Bearer ${KEY}`;
  return h;
}

async function upsert(table, rows, conflict) {
  if (ONLY && !ONLY.includes(table)) return;
  process.stdout.write(`${table.padEnd(17)} ${String(rows.length).padStart(6)} rækker `);
  if (DRY) {
    console.log('(dry-run, ikke sendt)');
    return;
  }
  for (let i = 0; i < rows.length; i += BATCH) {
    const chunk = rows.slice(i, i + BATCH);
    const res = await fetch(`${URL_}/rest/v1/${table}?on_conflict=${conflict}`, {
      method: 'POST',
      headers: headers(),
      body: JSON.stringify(chunk),
    });
    if (!res.ok) {
      console.log('');
      console.error(`Fejl i ${table}, rækker ${i}-${i + chunk.length}: HTTP ${res.status}`);
      console.error(await res.text());
      if (res.status === 404) console.error('Findes tabellen? Kør supabase/schema.sql i SQL Editor først.');
      if (res.status === 401 || res.status === 403) console.error('Tjek at SUPABASE_SECRET_KEY er den hemmelige nøgle.');
      process.exit(1);
    }
    process.stdout.write('.');
  }
  console.log(' ok');
}

const pick = (o, keys) => Object.fromEntries(keys.map((k) => [k, o[k] ?? null]));

const [publishers, series, creators, comics, franchises] = await Promise.all(
  ['publishers', 'series', 'creators', 'comics', 'franchises'].map(load),
);

console.log(DRY ? 'Dry-run: tjekker data uden at sende noget\n' : `Importerer til ${URL_}\n`);

// Udgivere: moderforlag først, så parent_id altid peger på en række der findes
const pubCols = ['id', 'name', 'parent_id', 'comic_count', 'series_count', 'year_first', 'year_last'];
await upsert('publishers', publishers.filter((p) => !p.parent_id).map((p) => pick(p, pubCols)), 'id');
await upsert('publishers', publishers.filter((p) => p.parent_id).map((p) => pick(p, pubCols)), 'id');

await upsert('series', series.map((s) => pick(s, [
  'id', 'name', 'name_variants', 'publisher_id', 'publisher_ids', 'year_first', 'year_last', 'comic_count', 'fantask_url',
])), 'id');

await upsert('creators', creators.map((c) => pick(c, [
  'id', 'name', 'fantask_author_id', 'roles', 'aliases', 'comic_count',
])), 'id');

await upsert('comics', comics.map((c) => pick(c, [
  'id', 'title', 'series_id', 'issue', 'publisher_id', 'year', 'year_is_floor', 'price_dkk', 'status',
  'story_title', 'part', 'part_of', 'image_status', 'cover_thumb_url', 'cover_large_url', 'url', 'description_raw',
])), 'id');

await upsert('comic_creators',
  comics.flatMap((c) => c.creators.map((r) => ({ comic_id: c.id, creator_id: r.creator_id, role: r.role }))),
  'comic_id,creator_id,role');

await upsert('franchises', franchises.map((f) => pick(f, [
  'id', 'name', 'type', 'universe', 'patterns', 'series_count', 'comic_count', 'year_first', 'year_last', 'publishers',
])), 'id');

await upsert('franchise_series',
  franchises.flatMap((f) => f.series_ids.map((sid) => ({ franchise_id: f.id, series_id: sid }))),
  'franchise_id,series_id');

console.log(DRY ? '\nData ser fint ud. Kør uden --dry-run for at importere.' : '\nFærdig.');
