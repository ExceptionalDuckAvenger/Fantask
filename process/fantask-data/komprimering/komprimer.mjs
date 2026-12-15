#!/usr/bin/env node
/**
 * Komprimerer thumbnails fra JPG til WebP.
 *
 *   node process/fantask-data/komprimering/komprimer.mjs                 # images/thumbs -> images/thumbs-webp, kvalitet 75
 *   node process/fantask-data/komprimering/komprimer.mjs <ind> <ud> 80   # egne mapper og kvalitet
 *
 * Køres fra roden af repoet. Kræver sharp: kør først `npm install` i denne mappe.
 * Originalerne ændres ikke. Hver fil gemmes med samme navn, fx 9733.jpg -> 9733.webp.
 * Der arbejdes på 10 billeder ad gangen, og til sidst udskrives størrelse før og efter.
 */
import sharp from 'sharp';
import { readdir, stat, mkdir } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const [
  inDir = path.join(ROOT, 'images', 'thumbs'),
  outDir = path.join(ROOT, 'images', 'thumbs-webp'),
  q = '75',
] = process.argv.slice(2);
const kvalitet = Number(q);
const SAMTIDIGE = 10;

await mkdir(outDir, { recursive: true });

const filer = (await readdir(inDir)).filter((f) => f.toLowerCase().endsWith('.jpg'));
let i = 0;
let foer = 0;
let efter = 0;
const fejl = [];

async function arbejder() {
  while (i < filer.length) {
    const f = filer[i++];
    const ind = path.join(inDir, f);
    const ud = path.join(outDir, path.parse(f).name + '.webp');
    try {
      await sharp(ind).webp({ quality: kvalitet, effort: 6 }).toFile(ud);
      // Begge størrelser hentes før de lægges til, så de parallelle arbejdere ikke overskriver hinanden
      const [a, b] = await Promise.all([stat(ind), stat(ud)]);
      foer += a.size;
      efter += b.size;
    } catch (e) {
      fejl.push(`${f}: ${e.message}`);
    }
  }
}

const start = Date.now();
await Promise.all(Array.from({ length: SAMTIDIGE }, arbejder));

const mb = (b) => (b / 1024 / 1024).toFixed(1) + ' MB';
const ok = filer.length - fejl.length;
console.log(`Filer: ${ok} ok, ${fejl.length} fejl`);
if (ok > 0) {
  console.log(`Før: ${mb(foer)}  Efter: ${mb(efter)}  (${((efter / foer) * 100).toFixed(1)} %)`);
  console.log(`Gns. pr. fil: ${(foer / ok / 1024).toFixed(1)} KB -> ${(efter / ok / 1024).toFixed(1)} KB`);
}
console.log(`Tid: ${((Date.now() - start) / 1000).toFixed(0)} s`);
if (fejl.length) console.log('Fejl:\n' + fejl.slice(0, 20).join('\n'));
