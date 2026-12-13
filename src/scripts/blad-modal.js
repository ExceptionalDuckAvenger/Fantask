// Modalen på seriesiden. Bruges af BladModal.astro.
// Kreatører og relaterede serier hentes direkte fra Supabase, når modalen åbnes.
import { hentData } from '../lib/supabase.js';
import { laegIKurv } from './kurv.js';

const modal = document.querySelector('#blad-modal');
const serieId = modal.dataset.serie;
let valgtBlad = null;
let relationerHentet = false;

const typeNavne = {
  figur: 'Samme figur',
  hold: 'Samme hold',
  licens: 'Samme licens',
  event: 'Samme event',
};

// Klik på et blad: fyld modalen ud og vis den
document.addEventListener('click', (event) => {
  const knap = event.target.closest('[data-blad]');
  if (!knap) return;

  valgtBlad = { ...knap.dataset };
  const kanKoebes = valgtBlad.status === 'available' && valgtBlad.pris;

  modal.querySelector('.modal-billede').src = valgtBlad.billede;
  modal.querySelector('.modal-billede').alt = `Forside: ${valgtBlad.titel}`;
  modal.querySelector('.modal-titel').textContent = valgtBlad.titel;
  modal.querySelector('.modal-pris').textContent = valgtBlad.prisTekst;
  modal.querySelector('.modal-status').textContent = kanKoebes ? '' : 'Ikke på lager';
  modal.querySelector('.modal-kurv-knap').disabled = !kanKoebes;
  modal.querySelector('.modal-kurv-knap').textContent = 'Læg i kurv';

  modal.showModal();
  visKreatorer(valgtBlad.id);
  visRelationer();
});

modal.querySelector('.modal-kurv-knap').addEventListener('click', (event) => {
  laegIKurv({
    id: Number(valgtBlad.id),
    titel: valgtBlad.titel,
    pris: Number(valgtBlad.pris),
    billede: valgtBlad.thumb,
  });
  event.target.textContent = 'Lagt i kurv ✓';
});

// Luk med krydset eller ved klik uden for modalen (Escape virker automatisk)
modal.querySelector('.modal-luk').addEventListener('click', () => modal.close());
modal.addEventListener('click', (event) => {
  if (event.target === modal) modal.close();
});

// Forfattere og tegnere til det valgte blad
async function visKreatorer(bladId) {
  const felt = modal.querySelector('.modal-kreatorer');
  felt.textContent = '';
  try {
    const raekker = await hentData('comic_creators', `comic_id=eq.${bladId}&select=role,creators(name)`);
    const forfattere = raekker.filter((r) => r.role === 'writer').map((r) => r.creators.name);
    const tegnere = raekker.filter((r) => r.role === 'artist').map((r) => r.creators.name);
    const linjer = [];
    if (forfattere.length) linjer.push(`Forfatter: ${forfattere.join(', ')}`);
    if (tegnere.length) linjer.push(`Tegner: ${tegnere.join(', ')}`);
    felt.textContent = linjer.join(' · ');
  } catch {
    felt.textContent = '';
  }
}

// Andre serier med samme figur, hold, licens eller event.
// Det er de samme for alle blade i serien, så de hentes kun første gang.
async function visRelationer() {
  if (relationerHentet) return;
  relationerHentet = true;

  const sektion = modal.querySelector('.modal-relationer');
  sektion.innerHTML = '<p>Henter relaterede serier …</p>';

  try {
    // 1. Hvilke figurer/hold/licenser/events hører serien til?
    const koblinger = await hentData('franchise_series', `series_id=eq.${serieId}&select=franchises(id,name,type)`);
    const franchises = koblinger.map((k) => k.franchises);

    if (franchises.length === 0) {
      sektion.innerHTML = '';
      return;
    }

    // 2. Hvilke andre serier hører til de samme?
    const ids = franchises.map((f) => f.id).join(',');
    const andre = await hentData(
      'franchise_series',
      `franchise_id=in.(${ids})&series_id=neq.${serieId}&select=franchise_id,series(id,name,publisher_id,year_first)`
    );

    sektion.innerHTML = '';
    for (const franchise of franchises) {
      const serier = andre
        .filter((a) => a.franchise_id === franchise.id)
        .map((a) => a.series)
        .slice(0, 8);
      if (serier.length === 0) continue;

      const gruppe = document.createElement('div');
      gruppe.innerHTML = `
        <h3>${typeNavne[franchise.type]}: <a href="/arkiv/franchises/${franchise.id}/">${franchise.name}</a></h3>
        <ul>
          ${serier.map((s) => `<li><a href="/arkiv/${s.publisher_id}/${s.id}/">${s.name}</a> (${s.year_first})</li>`).join('')}
        </ul>
      `;
      sektion.append(gruppe);
    }
  } catch {
    sektion.innerHTML = '<p>Kunne ikke hente relaterede serier.</p>';
  }
}
