// Topbarens søgefelt (mobil) og burger-menu. Bruges af Header.astro.
// Søgning på mobil: første klik på luppen folder feltet ud, næste klik søger.
// På desktop er feltet altid synligt, og luppen søger med det samme.
const soeg = document.querySelector('.top-soeg');
if (soeg) {
  const felt = soeg.querySelector('.top-soeg-felt');
  const erDesktop = window.matchMedia('(min-width: 1024px)');

  soeg.querySelector('.top-soeg-knap').addEventListener('click', (event) => {
    if (!erDesktop.matches && !soeg.classList.contains('er-aaben')) {
      event.preventDefault();
      soeg.classList.add('er-aaben');
      felt.focus();
    }
  });

  // Luk feltet igen, hvis man klikker væk fra det uden at have skrevet noget
  felt.addEventListener('blur', () => {
    if (felt.value === '') soeg.classList.remove('er-aaben');
  });
}

// Burger-menu: åbn/luk menuen på mobil
const burger = document.querySelector('.burger');
const menu = document.querySelector('#hovedmenu');

burger.addEventListener('click', () => {
  const erAaben = burger.getAttribute('aria-expanded') === 'true';
  burger.setAttribute('aria-expanded', String(!erAaben));
  menu.classList.toggle('er-aaben', !erAaben);
});
