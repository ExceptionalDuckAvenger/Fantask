// Kurven gemmes i browserens localStorage, så den huskes mellem sider.
// Hver vare: { id, titel, pris, billede, antal }
// Når kurven ændres, sendes eventet 'kurv-opdateret', så ikonet kan opdatere sig.

const NOEGLE = 'fantask-kurv';

export function hentKurv() {
  return JSON.parse(localStorage.getItem(NOEGLE) || '[]');
}

function gemKurv(kurv) {
  localStorage.setItem(NOEGLE, JSON.stringify(kurv));
  window.dispatchEvent(new Event('kurv-opdateret'));
}

export function laegIKurv(vare) {
  const kurv = hentKurv();
  const findes = kurv.find((v) => v.id === vare.id);

  if (findes) {
    findes.antal += 1;
  } else {
    kurv.push({ ...vare, antal: 1 });
  }

  gemKurv(kurv);
}

export function fjernFraKurv(id) {
  gemKurv(hentKurv().filter((v) => v.id !== id));
}

export function antalIKurv() {
  return hentKurv().reduce((sum, v) => sum + v.antal, 0);
}

export function totalPris() {
  return hentKurv().reduce((sum, v) => sum + v.pris * v.antal, 0);
}
