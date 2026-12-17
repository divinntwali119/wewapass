// Tirer vers le bas pour recharger : téléphone et tablette tactiles uniquement, sans bibliothèque.
(function tirerPourRecharger() {
  if (!('ontouchstart' in window)) return;
  const el = document.createElement('div');
  el.className = 'ptr';
  el.setAttribute('aria-hidden', 'true');
  el.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M20 12a8 8 0 1 1-2.6-5.9"/><path d="M20 4v5h-5"/></svg>';
  document.body.appendChild(el);
  const MAX = 130, GO = 92;
  let y0 = 0, dy = 0, on = false, busy = false;
  const haut = () => (document.scrollingElement || document.documentElement).scrollTop <= 0;
  const menuOuvert = () => {
    const m = document.getElementById('menu');
    return m && !m.classList.contains('hidden') && !matchMedia('(min-width: 1024px)').matches;
  };
  const bloque = (t) =>
    document.documentElement.classList.contains('sel-bloque') || menuOuvert() ||
    (t.closest && t.closest('input, textarea, select, [contenteditable], .leaflet-container, .sel-feuille, .sel-menu, .overflow-x-auto, .overflow-y-auto, .overflow-auto'));
  const regler = (d, anim) => {
    el.style.transition = anim ? 'transform .25s ease, opacity .25s' : 'none';
    el.style.transform = `translate(-50%, ${d - 56}px) rotate(${d * 3}deg)`;
    el.style.opacity = Math.min(1, d / 60);
    el.classList.toggle('is-ready', d >= GO);
  };
  addEventListener('touchstart', (e) => {
    if (busy || e.touches.length !== 1 || !haut() || bloque(e.target)) { on = false; return; }
    const entete = document.querySelector('.barre-haut');
    el.style.setProperty('--topbar-height', `${entete ? entete.getBoundingClientRect().bottom : 0}px`);
    y0 = e.touches[0].clientY; dy = 0; on = true;
  }, { passive: true });
  addEventListener('touchmove', (e) => {
    if (!on) return;
    if (e.touches.length !== 1) { on = false; if (dy) regler(0, true); dy = 0; return; }
    const d = e.touches[0].clientY - y0;
    if (d <= 0 || !haut()) { if (dy) regler(0, true); dy = 0; if (!haut()) on = false; return; }
    dy = Math.min(MAX, d * 0.5); regler(dy, false);
  }, { passive: true });
  const fin = () => {
    if (!on) return;
    on = false;
    if (dy >= GO) { busy = true; el.classList.add('is-spin'); regler(70, true); setTimeout(() => location.reload(), 250); }
    else regler(0, true);
    dy = 0;
  };
  addEventListener('touchend', fin, { passive: true });
  addEventListener('touchcancel', fin, { passive: true });
})();
