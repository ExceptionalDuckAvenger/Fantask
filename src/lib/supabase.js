// Hjælpefunktioner til at hente data fra Supabase.
// Vi bruger Supabases REST-API direkte med fetch, så vi ikke skal sende
// et ekstra JavaScript-bibliotek med til browseren (lav page weight).
// Filen bruges både når sitet bygges, og i browseren (modal og søgning).

const url = import.meta.env.PUBLIC_SUPABASE_URL;
const key = import.meta.env.PUBLIC_SUPABASE_PUBLISHABLE_KEY;

async function hent(tabel, query, ekstraHeaders = {}) {
  const svar = await fetch(`${url}/rest/v1/${tabel}?${query}`, {
    headers: {
      apikey: key,
      Authorization: `Bearer ${key}`,
      ...ekstraHeaders,
    },
  });

  if (!svar.ok) {
    throw new Error(`Kunne ikke hente ${tabel}: ${svar.status}`);
  }

  return svar;
}

// Henter én forespørgsel. Supabase giver højst 1000 rækker ad gangen.
// Eksempel: await hentData('series', 'select=id,name&publisher_id=eq.marvel')
export async function hentData(tabel, query = '') {
  const svar = await hent(tabel, query);
  return svar.json();
}

// Som hentData, men fortæller også hvor mange rækker der findes i alt
// (bruges til "Se alle (182)" og sider i søgningen).
// Supabase sender antallet i headeren Content-Range, fx "0-5/182".
export async function hentMedAntal(tabel, query = '') {
  const svar = await hent(tabel, query, { Prefer: 'count=exact' });
  const antal = Number(svar.headers.get('content-range')?.split('/')[1] ?? 0);
  return { data: await svar.json(), antal };
}

// Henter ALLE rækker ved at spørge 1000 ad gangen, indtil der ikke er flere.
// Bruges kun når sitet bygges (fx alle 34.000 blade).
export async function hentAlle(tabel, query = '') {
  const alle = [];
  let offset = 0;

  while (true) {
    const side = await hentData(tabel, `${query}&limit=1000&offset=${offset}`);
    alle.push(...side);
    if (side.length < 1000) break;
    offset += 1000;
  }

  return alle;
}
