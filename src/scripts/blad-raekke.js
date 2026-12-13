// Scroll-pilene på seriens rækker. Bruges af BladRaekke.astro.
// Scriptet kører én gang og sætter alle rækker på siden op.
for (const raekke of document.querySelectorAll('.raekke')) {
  const liste = raekke.querySelector('.blad-raekke');
  const venstre = raekke.querySelector('.pil--venstre');
  const hoejre = raekke.querySelector('.pil--hoejre');

  // Vis kun en pil, hvis der er mere at scrolle til i den retning
  function opdaterPile() {
    const kanVenstre = liste.scrollLeft > 1;
    const kanHoejre = liste.scrollLeft + liste.clientWidth < liste.scrollWidth - 1;
    venstre.classList.toggle('er-synlig', kanVenstre);
    hoejre.classList.toggle('er-synlig', kanHoejre);
  }

  // Find det blad, der ligger under pilen
  function bladUnder(pil) {
    const midte = pil.getBoundingClientRect().left + pil.offsetWidth / 2;
    const elementer = [...liste.children];
    return elementer.find((li) => {
      const kant = li.getBoundingClientRect();
      return kant.left <= midte && kant.right >= midte;
    });
  }

  // Afstanden fra ét blad til det næste (bredde + mellemrum)
  function trin(li) {
    return li.offsetWidth + parseFloat(getComputedStyle(liste).columnGap);
  }

  // Højre: bladet under pilen ender som nr. 2 fra venstre
  hoejre.addEventListener('click', () => {
    const li = bladUnder(hoejre);
    const afstand = li
      ? li.getBoundingClientRect().left - liste.getBoundingClientRect().left - trin(li)
      : liste.clientWidth;
    // Scroll mindst ét blad, så klikket altid flytter rækken
    liste.scrollBy({ left: Math.max(afstand, li ? trin(li) : 0), behavior: 'smooth' });
  });

  // Venstre: bladet under pilen ender som nr. 2 fra højre
  venstre.addEventListener('click', () => {
    const li = bladUnder(venstre);
    const afstand = li
      ? li.getBoundingClientRect().right - liste.getBoundingClientRect().right + trin(li)
      : -liste.clientWidth;
    liste.scrollBy({ left: Math.min(afstand, li ? -trin(li) : 0), behavior: 'smooth' });
  });

  liste.addEventListener('scroll', opdaterPile, { passive: true });
  new ResizeObserver(opdaterPile).observe(liste); // fx når vinduet ændrer størrelse
  opdaterPile();
}
