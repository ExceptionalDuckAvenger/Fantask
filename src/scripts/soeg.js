// Søgning i arkivet. Henter resultater direkte fra Supabase.
//
// Uden type:  tre sektioner (franchises, serier, blade) med højst 6 resultater hver.
// Med type:   kun den type, delt op i sider med 24 resultater.
//
// Søgningen gemmes i URL'en (?q=…&type=…&side=…) med history.pushState,
// så siden ikke genindlæses, men tilbage-knappen og links stadig virker.
import { hentData, hentMedAntal } from '../lib/supabase.js';

const PR_SEKTION = 6;
const PR_SIDE = 24;

const TYPER = {
  franchises: {
    titel: 'Figurer, hold og franchises',
    tabel: 'franchises',
    felt: 'name',
    select: 'id,name,type,series_count,comic_count,year_first,year_last,publishers',
    orden: 'comic_count.desc',
  },
  serier: {
    titel: 'Serier',
    tabel: 'series',
    felt: 'name',
    select: 'id,name,publisher_id,publisher_ids,year_first,year_last,comic_count',
    orden: 'comic_count.desc',
  },
  blade: {
    titel: 'Blade',
    tabel: 'comics',
    felt: 'title',
    select: 'id,title,series_id,publisher_id,year,price_dkk,cover_thumb_url',
    orden: 'year.desc,id.desc',
  },
};

const TYPE_NAVNE = { figur: 'Figur', hold: 'Hold', licens: 'Licens', event: 'Event' };

const form = document.querySelector('.soeg-form');
const felt = document.querySelector('#soeg-felt');
const status = document.querySelector('.soeg-status');
const resultater = document.querySelector('.soeg-resultater');

// Udgivernes navne hentes én gang (253 små rækker), så kortene kan vise dem
let udgivere;
async function udgiverNavne(ids) {
  udgivere ??= hentData('publishers', 'select=id,name').then((liste) => new Map(liste.map((u) => [u.id, u.name])));
  const map = await udgivere;
  const navne = ids.map((id) => map.get(id)).filter(Boolean);
  return navne.length > 3 ? `${navne.slice(0, 3).join(', ')} m.fl.` : navne.join(', ');
}

// ---------- Søgning ----------

function soegeQuery(type, q, antal, side = 1) {
  const t = TYPER[type];
  const moenster = encodeURIComponent(`*${q.replaceAll('*', '')}*`); // * betyder "hvad som helst"
  return `select=${t.select}&${t.felt}=ilike.${moenster}&order=${t.orden}&limit=${antal}&offset=${(side - 1) * antal}`;
}

async function soeg() {
  const params = new URLSearchParams(location.search);
  const q = (params.get('q') ?? '').trim();
  const type = TYPER[params.get('type')] ? params.get('type') : null;
  const side = Math.max(1, parseInt(params.get('side'), 10) || 1);

  felt.value = q;
  resultater.innerHTML = '';

  if (q.length < 2) {
    status.textContent = 'Skriv mindst 2 tegn.';
    return;
  }

  status.textContent = 'Søger …';
  try {
    if (type) {
      await visEnType(q, type, side);
    } else {
      await visAlleTyper(q);
    }
  } catch {
    status.textContent = 'Søgningen mislykkedes. Prøv igen.';
  }
}

// Tre sektioner med højst 6 resultater hver. De tre søgninger kører samtidig.
async function visAlleTyper(q) {
  const typer = Object.keys(TYPER);
  const svar = await Promise.all(typer.map((type) => hentMedAntal(TYPER[type].tabel, soegeQuery(type, q, PR_SEKTION))));

  const total = svar.reduce((sum, s) => sum + s.antal, 0);
  status.textContent = total === 0 ? `Ingen resultater for "${q}".` : `${total} resultater for "${q}".`;

  for (const [i, type] of typer.entries()) {
    const { data, antal } = svar[i];
    if (antal === 0) continue;
    const link = antal > PR_SEKTION ? `<a href="${url(q, type)}" class="se-alle" data-intern>Se alle ${antal}</a>` : '';
    resultater.append(await sektion(`${TYPER[type].titel} (${antal})`, type, data, link));
  }
}

// Kun én type, delt op i sider
async function visEnType(q, type, side) {
  const { data, antal } = await hentMedAntal(TYPER[type].tabel, soegeQuery(type, q, PR_SIDE, side));
  const sider = Math.max(1, Math.ceil(antal / PR_SIDE));

  status.innerHTML = `${antal} ${TYPER[type].titel.toLowerCase()} for "${escape(q)}". <a href="${url(q)}" data-intern>Vis alle typer</a>`;
  if (antal === 0) return;

  const navigation = `
    <nav class="sider" aria-label="Sider">
      ${side > 1 ? `<a href="${url(q, type, side - 1)}" data-intern>← Forrige</a>` : '<span></span>'}
      <span>Side ${side} af ${sider}</span>
      ${side < sider ? `<a href="${url(q, type, side + 1)}" data-intern>Næste →</a>` : '<span></span>'}
    </nav>`;
  resultater.append(await sektion(TYPER[type].titel, type, data, navigation));
}

// ---------- Visning ----------

async function sektion(titel, type, data, bund) {
  const element = document.createElement('section');
  element.className = 'sektion';
  const liste = type === 'blade' ? 'soeg-blade' : 'kort-grid';
  const punkter = await Promise.all(data.map((raekke) => visResultat(type, raekke)));
  element.innerHTML = `
    <h2>${titel}</h2>
    <ul class="${liste}">${punkter.join('')}</ul>
    ${bund}`;
  return element;
}

async function visResultat(type, r) {
  if (type === 'blade') {
    return `
      <li>
        <a href="/arkiv/${r.publisher_id}/${r.series_id}/" class="soeg-blad">
          <img src="${r.cover_thumb_url ?? '/ingen-billede.svg'}" alt="" width="150" height="225" loading="lazy">
          <span>${escape(r.title)}</span>
          ${r.price_dkk != null ? `<span class="soeg-pris">${Number(r.price_dkk).toLocaleString('da-DK')} kr.</span>` : ''}
        </a>
      </li>`;
  }

  const erFranchise = type === 'franchises';
  const href = erFranchise ? `/arkiv/franchises/${r.id}/` : `/arkiv/${r.publisher_id}/${r.id}/`;
  const udgiverIds = erFranchise
    ? Object.entries(r.publishers ?? {}).sort((a, b) => b[1] - a[1]).map(([id]) => id)
    : r.publisher_ids;
  const aar = r.year_first === r.year_last ? r.year_first : `${r.year_first}–${r.year_last}`;

  return `
    <li>
      <article class="kort">
        <div class="kort-tekst">
          ${erFranchise ? `<p class="kort-type">${TYPE_NAVNE[r.type]}</p>` : ''}
          <h3 class="kort-navn"><a href="${href}">${escape(r.name)}</a></h3>
          <ul class="kort-info">
            <li>${r.comic_count} blade</li>
            ${erFranchise ? `<li>${r.series_count} serier</li>` : ''}
            <li>${aar}</li>
            <li>${await udgiverNavne(udgiverIds)}</li>
          </ul>
        </div>
      </article>
    </li>`;
}

// Tekst fra databasen indsættes som tekst, ikke HTML
function escape(tekst) {
  const div = document.createElement('div');
  div.textContent = tekst;
  return div.innerHTML;
}

function url(q, type, side) {
  const params = new URLSearchParams({ q });
  if (type) params.set('type', type);
  if (side > 1) params.set('side', side);
  return `/soeg/?${params}`;
}

// ---------- Navigation uden genindlæsning ----------

function gaaTil(nyUrl) {
  history.pushState(null, '', nyUrl);
  soeg();
  window.scrollTo(0, 0);
}

// Ny søgning i feltet: start forfra med alle typer
form.addEventListener('submit', (event) => {
  event.preventDefault();
  gaaTil(url(felt.value.trim()));
});

// "Se alle", "Vis alle typer" og sidelinks (markeret med data-intern)
for (const omraade of [resultater, status]) {
  omraade.addEventListener('click', (event) => {
    const link = event.target.closest('a[data-intern]');
    if (!link) return;
    event.preventDefault();
    gaaTil(link.href);
  });
}

// Browserens tilbage/frem-knapper
window.addEventListener('popstate', soeg);

soeg();
