// Écran agent : caméra (html5-qrcode) et position au moment du scan.
(() => {
  const form = document.getElementById('form-scan');
  if (!form) return;
  const etat = document.getElementById('etat');
  const bouton = document.getElementById('bouton-camera');
  let lecteur = null;

  const position = () => new Promise((resolve) => {
    if (!navigator.geolocation) return resolve(null);
    navigator.geolocation.getCurrentPosition((p) => resolve(p.coords), () => resolve(null),
      { enableHighAccuracy: true, timeout: 4000, maximumAge: 10000 });
  });

  async function envoyer(code) {
    form.code.value = code;
    etat.textContent = 'Lecture de la position…';
    const c = await position();
    form.lat.value = c ? c.latitude : '';
    form.lon.value = c ? c.longitude : '';
    form.precision.value = c ? Math.round(c.accuracy) : '';
    form.submit();
  }

  form.addEventListener('submit', (e) => { e.preventDefault(); if (form.code.value.trim()) envoyer(form.code.value); });
  document.querySelectorAll('[data-code]').forEach((b) => b.addEventListener('click', () => envoyer(b.dataset.code)));

  bouton.addEventListener('click', async () => {
    if (!window.isSecureContext) {
      etat.textContent = 'La caméra demande une adresse en https (ou localhost). Saisissez le code ci-dessous.';
      return;
    }
    bouton.disabled = true;
    etat.textContent = 'Ouverture de la caméra…';
    try {
      lecteur = new Html5Qrcode('camera');
      let lu = false;
      await lecteur.start({ facingMode: 'environment' }, { fps: 10, qrbox: 220 }, async (texte) => {
        if (lu) return;
        lu = true;
        await lecteur.stop();
        envoyer(texte);
      });
      bouton.hidden = true;
      document.querySelector('.cadre').hidden = true;
      etat.textContent = 'Placez le QR dans le cadre.';
    } catch (_) {
      bouton.disabled = false;
      etat.textContent = 'Caméra indisponible. Autorisez-la dans le navigateur, ou saisissez le code.';
    }
  });
})();
