// Kurv-ikonet med tæller og det udfoldelige panel. Bruges af Kurv.astro.
// Selve kurven (gem, læg i, fjern) ligger i kurv.js.
import { hentKurv, fjernFraKurv, antalIKurv, totalPris } from './kurv.js';

const knap = document.querySelector('.kurv-knap');
const panel = document.querySelector('#kurv-panel');
const taeller = document.querySelector('.kurv-taeller');
const liste = document.querySelector('.kurv-liste');
const total = document.querySelector('.kurv-total');

function visKurv() {
  const kurv = hentKurv();
  taeller.textContent = antalIKurv();

  if (kurv.length === 0) {
    liste.innerHTML = '<li>Kurven er tom</li>';
    total.textContent = '';
    return;
  }

  liste.innerHTML = '';
  for (const vare of kurv) {
    const li = document.createElement('li');
    li.className = 'kurv-vare';
    li.innerHTML = `
      <img src="${vare.billede}" alt="" width="40" height="60">
      <span>${vare.antal} × ${vare.titel}</span>
      <button class="fjern" aria-label="Fjern ${vare.titel}">✕</button>
    `;
    li.querySelector('.fjern').addEventListener('click', () => fjernFraKurv(vare.id));
    liste.append(li);
  }
  total.textContent = `Total: ${totalPris().toLocaleString('da-DK')} kr.`;
}

knap.addEventListener('click', () => {
  const erAaben = knap.getAttribute('aria-expanded') === 'true';
  knap.setAttribute('aria-expanded', String(!erAaben));
  panel.hidden = erAaben;
});

window.addEventListener('kurv-opdateret', visKurv);
visKurv();
