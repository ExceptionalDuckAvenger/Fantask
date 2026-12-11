// Lille hjælpefunktion til at hente data fra Supabase.
// Vi bruger Supabases REST-API direkte med fetch, så vi ikke skal sende
// et ekstra JavaScript-bibliotek med til browseren (lav page weight).
//
// Eksempel:
//   const comics = await hentData('comics', 'select=id,title,year&limit=12');

const url = import.meta.env.PUBLIC_SUPABASE_URL;
const key = import.meta.env.PUBLIC_SUPABASE_PUBLISHABLE_KEY;

export async function hentData(tabel, query = '') {
  const svar = await fetch(`${url}/rest/v1/${tabel}?${query}`, {
    headers: {
      apikey: key,
      Authorization: `Bearer ${key}`,
    },
  });

  if (!svar.ok) {
    throw new Error(`Kunne ikke hente ${tabel}: ${svar.status}`);
  }

  return svar.json();
}
