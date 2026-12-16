// Thème et menu mobile.
document.addEventListener('click', (e) => {
  if (e.target.closest('[data-theme]')) {
    const sombre = document.documentElement.classList.toggle('dark');
    try { localStorage.setItem('wewa.theme', sombre ? 'dark' : 'light'); } catch (_) {}
  }
  const bouton = e.target.closest('[data-menu]');
  if (bouton) {
    const menu = document.getElementById('menu');
    const ferme = menu.classList.toggle('hidden');
    document.querySelector('header [data-menu]').setAttribute('aria-expanded', String(!ferme));
  }
  // Un lien du menu public le referme : la page peut rester la même (ancre).
  if (e.target.closest('.menu a')) {
    document.getElementById('menu').classList.add('hidden');
    document.querySelector('header [data-menu]').setAttribute('aria-expanded', 'false');
  }
  if (e.target.closest('[data-imprimer]')) window.print();
  const choix = e.target.closest('[data-verdict]');
  if (choix) {
    document.querySelectorAll('[data-verdict]').forEach((b) => b.setAttribute('aria-pressed', String(b === choix)));
    document.querySelectorAll('[data-ecran]').forEach((n) => { n.hidden = n.dataset.ecran !== choix.dataset.verdict; });
  }
});

// Application installable : le service worker garde seulement les fichiers statiques et la page « hors ligne ».
if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => { navigator.serviceWorker.register('/sw.js', { scope: '/' }).catch(() => {}); });
}
