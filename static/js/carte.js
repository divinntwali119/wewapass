// Carte des scans : interrogation toutes les 5 secondes.
(() => {
  const racine = document.getElementById('carte');
  // Kinshasa : de Kintambo à N'djili, du fleuve à Kisenso. On ne peut pas s'éloigner de la ville.
  const VILLE = L.latLngBounds([-4.47, 15.20], [-4.27, 15.50]);
  const carte = L.map(racine, { minZoom: 11, maxBounds: VILLE.pad(0.25), maxBoundsViscosity: 0.8, zoomSnap: 0.5 }).fitBounds(VILLE);
  const fonds = {
    'Plan': L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, className: 'tuile-plan', attribution: '&copy; OpenStreetMap' }),
    'Satellite': L.tileLayer('https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}',
      { maxZoom: 19, attribution: 'Imagerie &copy; Esri' }),
  };
  Object.values(fonds)[0].addTo(carte);
  L.control.layers(fonds, null, { position: 'topright', collapsed: true }).addTo(carte);
  L.control.scale({ imperial: false, position: 'bottomleft' }).addTo(carte);
  const Recentrer = L.Control.extend({
    options: { position: 'topleft' },
    onAdd() {
      const b = L.DomUtil.create('button', 'recentrer leaflet-bar');
      b.type = 'button'; b.title = 'Voir toute la ville'; b.setAttribute('aria-label', 'Voir toute la ville');
      b.textContent = '⌖';
      L.DomEvent.disableClickPropagation(b);
      b.addEventListener('click', () => carte.fitBounds(VILLE));
      return b;
    },
  });
  new Recentrer().addTo(carte);
  // Les postes de contrôle : repères neutres, leur nom apparaît quand on se rapproche.
  const postes = L.layerGroup().addTo(carte);
  const noms = () => racine.classList.toggle('noms-postes', carte.getZoom() >= 13);
  carte.on('zoomend', noms); noms();
  const groupe = L.markerClusterGroup({
    maxClusterRadius: 36,
    // Neutre : les couleurs sont réservées aux statuts.
    iconCreateFunction: (c) => L.divIcon({ className: 'groupe', html: String(c.getChildCount()), iconSize: [32, 32] }),
  }).addTo(carte);
  const filtres = document.getElementById('filtres');
  const fil = document.getElementById('fil');
  const alerte = document.getElementById('alerte');
  const direct = document.getElementById('direct');
  const simuler = document.getElementById('simuler');
  const LIBELLES = { vert: 'En règle', orange: 'Expire bientôt', rouge: 'Pas en règle', inconnu: 'QR non reconnu' };
  let dernier = 0;
  let generation = 0;

  // Toujours textContent : les plaques viennent de la saisie des usagers.
  const el = (balise, classe, texte) => {
    const n = document.createElement(balise);
    if (classe) n.className = classe;
    if (texte) n.textContent = texte;
    return n;
  };

  function fiche(p) {
    const boite = el('div', 'space-y-1');
    boite.append(el('p', 'font-bold', p.plaque), el('p', '', `${LIBELLES[p.statut]} · ${p.heure}`));
    if (p.lieu) boite.append(el('p', '', `${p.lieu} (${p.district})`));
    if (p.conducteur_nom) boite.append(el('p', '', `Conducteur : ${p.conducteur_nom}`));
    boite.append(el('p', '', `Agent : ${p.agent}`));
    p.motifs.forEach((m) => boite.append(el('p', '', m)));
    if (p.engin) {
      const lien = el('a', 'font-medium underline', 'Ouvrir la fiche');
      lien.href = `/supervision/engins/${p.engin}/`;
      boite.append(lien);
    }
    return boite;
  }

  function ligne(p, marqueur) {
    const li = el('li', 'border-b border-line last:border-0');
    const b = el('button', 'flex w-full items-center gap-3 px-4 py-2.5 text-left text-sm hover:bg-subtle');
    b.type = 'button';
    const texte = el('span', 'min-w-0 flex-1');
    texte.append(el('span', 'block font-semibold', p.plaque),
      el('span', 'block truncate text-xs text-muted', `${p.statut === 'inconnu' ? '' : `${LIBELLES[p.statut]} · `}${marqueur ? (p.lieu || p.district) : 'sans position'}`));
    b.append(el('span', `point point-${p.statut}`), texte, el('span', 'text-xs tabular-nums text-muted', p.heure));
    if (marqueur) b.addEventListener('click', () => groupe.zoomToShowLayer(marqueur, () => marqueur.openPopup()));
    li.append(b);
    return li;
  }

  async function charger(complet) {
    if (complet) { generation += 1; dernier = 0; }
    const moi = generation;
    const q = new URLSearchParams(new FormData(filtres));
    q.set('depuis', dernier);
    if (simuler.checked) q.set('simuler', '1');
    const etat = document.getElementById('etat-carte');
    let donnees;
    try {
      const r = await fetch(`${racine.dataset.url}?${q}`);
      if (!r.ok) throw new Error(r.status);
      donnees = await r.json();
    } catch (_) {
      etat.textContent = 'Connexion perdue. Nouvel essai dans 5 secondes.';
      return;
    }
    if (moi !== generation) return;
    etat.textContent = '';
    if (complet) { groupe.clearLayers(); fil.replaceChildren(); alerte.hidden = true; }
    if (!postes.getLayers().length) {
      donnees.postes.forEach((s) => L.circleMarker([s.lat, s.lon], { radius: 4, weight: 2, color: '#64748b', fillColor: '#fff', fillOpacity: 1, interactive: false })
        .bindTooltip(s.nom, { permanent: true, direction: 'right', offset: [6, 0], className: 'nom-poste' }).addTo(postes));
    }
    const premiere = dernier === 0;
    dernier = donnees.dernier;
    donnees.features.forEach(({ geometry, properties: p }) => {
      let m = null;
      if (geometry) {
        const [lon, lat] = geometry.coordinates;
        m = L.marker([lat, lon], { icon: L.divIcon({ className: `marqueur point-${p.statut}${premiere ? '' : ' nouveau'}`, iconSize: [18, 18] }) })
          .bindPopup(fiche(p));
        groupe.addLayer(m);
      }
      fil.prepend(ligne(p, m));
      if (p.vole) {
        alerte.hidden = false;
        document.getElementById('alerte-texte').textContent = `Moto volée scannée : ${p.plaque} à ${p.heure}, ${p.lieu ? `${p.lieu}, ` : ''}district ${p.district}.`;
        alerte.onclick = () => m && groupe.zoomToShowLayer(m, () => m.openPopup());
      }
    });
    while (fil.children.length > 20) fil.lastElementChild.remove();
    document.getElementById('vide').hidden = fil.children.length > 0;
    Object.entries(donnees.compteurs).forEach(([k, v]) => {
      const n = document.querySelector(`[data-compteur="${k}"]`);
      if (n) n.textContent = v;
    });
  }

  filtres.addEventListener('change', () => {
    document.getElementById('dates').hidden = filtres.periode.value !== 'libre';
    charger(true);
  });
  filtres.addEventListener('submit', (e) => e.preventDefault());
  // Les compteurs d'une période glissante sont recalculés à chaque passage côté serveur.
  setInterval(() => { if (direct.checked && !document.hidden) charger(false); }, 5000);
  charger(true);
})();
