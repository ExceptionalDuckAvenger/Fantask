// Data til arkivet. Hentes fra Supabase, når sitet bygges.
// Hver hent-funktion husker sit resultat, så data kun hentes én gang pr. build,
// selvom mange sider beder om det.
import { existsSync, readdirSync } from 'node:fs';
import { hentAlle } from './supabase.js';

let udgivere, serier, blade, lokaleBilleder;

export function hentUdgivere() {
  udgivere ??= hentAlle('publishers', 'select=id,name,comic_count,series_count,year_first,year_last&order=name');
  return udgivere;
}

export function hentSerier() {
  serier ??= hentAlle('series', 'select=id,name,publisher_id,year_first,year_last,comic_count&order=name');
  return serier;
}

export function hentBlade() {
  blade ??= hentAlle(
    'comics',
    'select=id,title,series_id,issue,year,year_is_floor,price_dkk,status,image_status,cover_thumb_url,cover_large_url&order=id'
  );
  return blade;
}

// Lille billede: brug den lokale fil i public/thumbs/, hvis den findes,
// ellers Fantasks eget billede.
export function thumbUrl(blad) {
  lokaleBilleder ??= new Set(
    existsSync('public/thumbs') ? readdirSync('public/thumbs').map((fil) => parseInt(fil, 10)) : []
  );
  return lokaleBilleder.has(blad.id) ? `/thumbs/${blad.id}.jpg` : blad.cover_thumb_url;
}

// Sorterer numre som tal, så "2" kommer før "10". Numre uden tal kommer sidst.
export function sammenlignNumre(a, b) {
  const talA = parseInt(a.issue, 10);
  const talB = parseInt(b.issue, 10);
  if (isNaN(talA) && isNaN(talB)) return String(a.issue).localeCompare(String(b.issue));
  if (isNaN(talA)) return 1;
  if (isNaN(talB)) return -1;
  return talA - talB || String(a.issue).localeCompare(String(b.issue));
}

export function formatPris(pris) {
  return pris == null ? '' : `${Number(pris).toLocaleString('da-DK')} kr.`;
}
