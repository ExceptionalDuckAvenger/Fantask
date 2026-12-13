// Data til arkivet. Hentes fra Supabase, når sitet bygges.
// hentArkiv() henter alt én gang pr. build og samler det i opslag,
// som siderne kan slå op i (fx "alle blade i serie 1265").
import { hentAlle } from './supabase.js';

let arkiv;

export function hentArkiv() {
  arkiv ??= byggArkiv();
  return arkiv;
}

async function byggArkiv() {
  const [udgivere, serier, blade, franchises, koblinger] = await Promise.all([
    hentAlle('publishers', 'select=id,name,comic_count,series_count,year_first,year_last&order=name'),
    hentAlle('series', 'select=id,name,publisher_id,publisher_ids,year_first,year_last,comic_count&order=name'),
    hentAlle(
      'comics',
      'select=id,title,series_id,publisher_id,issue,year,year_is_floor,price_dkk,status,image_status,cover_thumb_url,cover_large_url&order=id'
    ),
    hentAlle('franchises', 'select=id,name,type,series_count,comic_count,year_first,year_last,publishers&order=name'),
    hentAlle('franchise_series', 'select=franchise_id,series_id'),
  ]);

  const udgiverMap = new Map(udgivere.map((u) => [u.id, u]));
  const serieMap = new Map(serier.map((s) => [s.id, s]));

  // Blade pr. serie og pr. udgiver
  const bladePrSerie = grupper(blade, (b) => b.series_id);
  const bladePrUdgiver = grupper(blade, (b) => b.publisher_id);

  // Serier pr. udgiver og pr. franchise (figur, hold, licens eller event)
  const seriePrUdgiver = grupper(serier, (s) => s.publisher_id);
  const seriePrFranchise = new Map();
  for (const k of koblinger) {
    if (!seriePrFranchise.has(k.franchise_id)) seriePrFranchise.set(k.franchise_id, []);
    seriePrFranchise.get(k.franchise_id).push(serieMap.get(k.series_id));
  }

  // Blade pr. franchise = alle blade i franchisens serier
  const bladePrFranchise = new Map();
  for (const [id, serierIFranchise] of seriePrFranchise) {
    bladePrFranchise.set(id, serierIFranchise.flatMap((s) => bladePrSerie.get(s.id) ?? []));
  }

  return {
    udgivere,
    serier,
    franchises,
    udgiverMap,
    bladePrSerie,
    bladePrUdgiver,
    bladePrFranchise,
    seriePrUdgiver,
    seriePrFranchise,
  };
}

// Laver et opslag: nøgle -> liste af elementer
function grupper(liste, noegle) {
  const map = new Map();
  for (const element of liste) {
    const n = noegle(element);
    if (!map.has(n)) map.set(n, []);
    map.get(n).push(element);
  }
  return map;
}

// ---------- Collage til kort ----------
// Vælger billeder til et kort: helst 6x2, ellers 3x1, 2x1 eller 1 billede.
// Billederne fordeles ligeligt over årstalsrækken: første billede er fra det
// første år, sidste billede fra det sidste år, og resten fra årene imellem.
// Valget er tilfældigt inden for hvert år og huskes, så samme kort ser ens ud på alle sider.

const collager = new Map();
const LAYOUTS = [
  { kolonner: 6, raekker: 2 },
  { kolonner: 3, raekker: 1 },
  { kolonner: 2, raekker: 1 },
  { kolonner: 1, raekker: 1 },
];

// layouts: de layouts der må bruges, største først. Forsiden bruger fx [{ kolonner: 18, raekker: 3 }].
export function lavCollage(noegle, blade, layouts = LAYOUTS) {
  if (collager.has(noegle)) return collager.get(noegle);

  const medBillede = blade.filter((b) => b.image_status === 'ok' && b.cover_thumb_url);
  const layout = layouts.find((l) => l.kolonner * l.raekker <= medBillede.length) ?? LAYOUTS.at(-1);
  const antal = layout.kolonner * layout.raekker;

  // Blandede bunker af blade, én pr. år
  const prAar = grupper(medBillede, (b) => b.year);
  for (const bunke of prAar.values()) bland(bunke);
  const aar = [...prAar.keys()].sort((a, b) => a - b);

  const valgte = [];
  for (let i = 0; i < antal && aar.length > 0; i++) {
    // Det år, der ligger på plads i af antal på tidslinjen
    const maal = antal === 1 ? aar.at(-1) : aar[0] + ((aar.at(-1) - aar[0]) * i) / (antal - 1);
    // Tag et blad fra det nærmeste år, der stadig har blade tilbage
    const naermeste = aar
      .filter((a) => prAar.get(a).length > 0)
      .sort((a, b) => Math.abs(a - maal) - Math.abs(b - maal))[0];
    valgte.push(prAar.get(naermeste).pop());
  }

  valgte.sort((a, b) => a.year - b.year || sammenlignNumre(a, b)); // ældste først
  const collage = {
    ...layout,
    billeder: valgte.length ? valgte.map((b) => b.cover_thumb_url) : ['/ingen-billede.svg'],
  };
  collager.set(noegle, collage);
  return collage;
}

function bland(liste) {
  for (let i = liste.length - 1; i > 0; i--) {
    const j = Math.floor(Math.random() * (i + 1));
    [liste[i], liste[j]] = [liste[j], liste[i]];
  }
}

// ---------- Små hjælpefunktioner ----------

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

export function aarSpaend(fra, til) {
  return fra === til ? String(fra) : `${fra}–${til}`;
}

// Navne på udgivere, fx "Marvel, DC, Image m.fl."
export function udgiverNavne(ids, udgiverMap) {
  const navne = ids.map((id) => udgiverMap.get(id)?.name).filter(Boolean);
  return navne.length > 3 ? `${navne.slice(0, 3).join(', ')} m.fl.` : navne.join(', ');
}

// Franchisens udgivere sorteret efter flest blade
export function franchiseUdgivere(franchise) {
  return Object.entries(franchise.publishers ?? {})
    .sort((a, b) => b[1] - a[1])
    .map(([id]) => id);
}

export const TYPE_NAVNE = { figur: 'Figur', hold: 'Hold', licens: 'Licens', event: 'Event' };

// ---------- Data til kort ----------
// Hver funktion returnerer det, <Kort> skal vise for en udgiver, franchise eller serie.

export function kortForUdgiver(udgiver, arkiv) {
  return {
    navn: udgiver.name,
    href: `/arkiv/${udgiver.id}/`,
    blade: udgiver.comic_count,
    serier: udgiver.series_count,
    aar: aarSpaend(udgiver.year_first, udgiver.year_last),
    collage: lavCollage(`udgiver:${udgiver.id}`, arkiv.bladePrUdgiver.get(udgiver.id) ?? []),
  };
}

export function kortForFranchise(franchise, arkiv) {
  return {
    navn: franchise.name,
    href: `/arkiv/franchises/${franchise.id}/`,
    type: TYPE_NAVNE[franchise.type],
    blade: franchise.comic_count,
    serier: franchise.series_count,
    aar: aarSpaend(franchise.year_first, franchise.year_last),
    udgivere: udgiverNavne(franchiseUdgivere(franchise), arkiv.udgiverMap),
    collage: lavCollage(`franchise:${franchise.id}`, arkiv.bladePrFranchise.get(franchise.id) ?? []),
  };
}

export function kortForSerie(serie, arkiv) {
  return {
    navn: serie.name,
    href: `/arkiv/${serie.publisher_id}/${serie.id}/`,
    blade: serie.comic_count,
    aar: aarSpaend(serie.year_first, serie.year_last),
    udgivere: udgiverNavne(serie.publisher_ids, arkiv.udgiverMap),
    collage: lavCollage(`serie:${serie.id}`, arkiv.bladePrSerie.get(serie.id) ?? []),
  };
}
