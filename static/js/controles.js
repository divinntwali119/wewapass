// Contrôles de formulaire aux couleurs de Wewa Pass : liste déroulante et calendrier.
// Le <select> et le <input type="date"> d'origine restent dans la page (cachés) : le formulaire, les filtres et la carte
// continuent de lire leurs valeurs et d'écouter leur événement « change ». Ajoutez data-natif pour garder le contrôle du système.
(() => {
  const svg = (chemin) => `<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">${chemin}</svg>`;
  const CHEVRON = svg('<path d="m6 9 6 6 6-6"/>');
  const COCHE = svg('<path d="M20 6 9 17l-5-5"/>');
  const CALENDRIER = svg('<path d="M8 2v4"/><path d="M16 2v4"/><rect width="18" height="18" x="3" y="4" rx="2"/><path d="M3 10h18"/>');
  const GAUCHE = svg('<path d="m15 18-6-6 6-6"/>');
  const DROITE = svg('<path d="m9 18 6-6-6-6"/>');

  const mobile = () => matchMedia('(max-width: 639px)').matches;
  let ouvert = null;

  function fermer() {
    if (!ouvert) return;
    const { elements, retour, nettoyer } = ouvert;
    ouvert = null;
    elements.forEach((e) => e.remove());
    document.documentElement.classList.remove('sel-bloque');
    nettoyer();
    if (retour) retour.focus({ preventScroll: true });
  }

  // Affiche `contenu` en feuille depuis le bas (mobile) ou en menu sous le bouton (ordinateur).
  function afficher(bouton, titre, contenu, large) {
    fermer();
    const elements = [];
    let panneau;
    if (mobile()) {
      const fond = document.createElement('div');
      fond.className = 'sel-fond';
      fond.addEventListener('click', fermer);
      panneau = document.createElement('div');
      panneau.className = 'sel-feuille';
      panneau.setAttribute('role', 'dialog');
      panneau.setAttribute('aria-label', titre);
      if (titre) { const t = document.createElement('p'); t.className = 'sel-titre'; t.textContent = titre; panneau.append(t); }
      elements.push(fond, panneau);
      document.documentElement.classList.add('sel-bloque');
    } else {
      panneau = document.createElement('div');
      panneau.className = 'sel-menu';
      elements.push(panneau);
    }
    panneau.append(contenu);
    elements.forEach((e) => document.body.append(e));
    if (!mobile()) {
      const r = bouton.getBoundingClientRect();
      panneau.style.minWidth = `${Math.max(r.width, large ? 280 : 0)}px`;
      const h = panneau.offsetHeight;
      const place = window.innerHeight - r.bottom;
      const dessus = place < h + 12 && r.top > place;
      panneau.style.left = `${Math.min(r.left, window.innerWidth - panneau.offsetWidth - 8)}px`;
      panneau.style.top = dessus ? `${Math.max(8, r.top - h - 4)}px` : `${r.bottom + 4}px`;
      panneau.style.maxHeight = `${Math.max(160, (dessus ? r.top : place) - 16)}px`;
    }
    const suivre = () => { if (!mobile()) fermer(); };
    const dehors = (e) => { if (!panneau.contains(e.target) && !bouton.contains(e.target)) fermer(); };
    const touche = (e) => { if (e.key === 'Escape') { e.preventDefault(); fermer(); } };
    window.addEventListener('resize', suivre);
    window.addEventListener('scroll', suivre, true);
    document.addEventListener('pointerdown', dehors, true);
    document.addEventListener('keydown', touche);
    ouvert = {
      elements, retour: bouton,
      nettoyer: () => {
        window.removeEventListener('resize', suivre);
        window.removeEventListener('scroll', suivre, true);
        document.removeEventListener('pointerdown', dehors, true);
        document.removeEventListener('keydown', touche);
        bouton.setAttribute('aria-expanded', 'false');
      },
    };
    bouton.setAttribute('aria-expanded', 'true');
    return panneau;
  }

  function titreDe(champ) {
    const label = champ.id && document.querySelector(`label[for="${CSS.escape(champ.id)}"]`);
    return ((label && label.textContent) || champ.getAttribute('aria-label') || '').trim();
  }

  function creerBouton(champ, icone) {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'sel';
    b.setAttribute('aria-haspopup', 'dialog');
    b.setAttribute('aria-expanded', 'false');
    b.innerHTML = `<span class="sel-texte"></span>${icone}`;
    champ.classList.add('sel-natif');
    champ.tabIndex = -1;
    champ.setAttribute('aria-hidden', 'true');
    champ.insertAdjacentElement('afterend', b);
    const label = champ.id && document.querySelector(`label[for="${CSS.escape(champ.id)}"]`);
    if (label) label.addEventListener('click', (e) => { e.preventDefault(); b.focus(); });
    return b;
  }

  // ---------- Liste déroulante ----------
  function liste(select) {
    if (select.multiple || 'natif' in select.dataset || select.dataset.pret) return;
    select.dataset.pret = '1';
    const bouton = creerBouton(select, CHEVRON);
    const texte = bouton.querySelector('.sel-texte');
    const titre = titreDe(select);
    const maj = () => {
      const o = select.options[select.selectedIndex];
      texte.textContent = o ? o.textContent.trim() : '';
      bouton.setAttribute('aria-label', `${titre ? titre + ' : ' : ''}${texte.textContent}`);
      bouton.disabled = select.disabled;
    };
    select.addEventListener('change', maj);
    if (select.form) select.form.addEventListener('reset', () => setTimeout(maj));
    maj();

    const ouvrir = () => {
      const ul = document.createElement('div');
      ul.className = 'sel-liste';
      ul.setAttribute('role', 'listbox');
      [...select.options].forEach((o, i) => {
        const b = document.createElement('button');
        b.type = 'button';
        b.className = 'sel-option';
        b.setAttribute('role', 'option');
        b.setAttribute('aria-selected', String(i === select.selectedIndex));
        b.disabled = o.disabled;
        b.innerHTML = `<span>${o.textContent.trim()}</span>${i === select.selectedIndex ? COCHE : ''}`;
        b.addEventListener('click', () => {
          select.selectedIndex = i;
          select.dispatchEvent(new Event('change', { bubbles: true }));
          fermer();
        });
        ul.append(b);
      });
      ul.addEventListener('keydown', (e) => {
        const options = [...ul.querySelectorAll('.sel-option:not(:disabled)')];
        const i = options.indexOf(document.activeElement);
        if (e.key === 'ArrowDown') { e.preventDefault(); options[Math.min(i + 1, options.length - 1)].focus(); }
        if (e.key === 'ArrowUp') { e.preventDefault(); options[Math.max(i - 1, 0)].focus(); }
        if (e.key === 'Home') { e.preventDefault(); options[0].focus(); }
        if (e.key === 'End') { e.preventDefault(); options[options.length - 1].focus(); }
      });
      afficher(bouton, titre, ul);
      (ul.querySelector('[aria-selected="true"]') || ul.querySelector('.sel-option')).focus({ preventScroll: false });
    };
    bouton.addEventListener('click', ouvrir);
    bouton.addEventListener('keydown', (e) => {
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') { e.preventDefault(); ouvrir(); }
    });
  }

  // ---------- Calendrier ----------
  const pad = (n) => String(n).padStart(2, '0');
  const iso = (d) => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const lire = (texte) => { const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(texte || ''); return m ? new Date(+m[1], +m[2] - 1, +m[3]) : null; };
  const lisible = (d) => d.toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' });

  function date(champ) {
    if ('natif' in champ.dataset || champ.dataset.pret) return;
    champ.dataset.pret = '1';
    const titre = titreDe(champ);
    const mini = lire(champ.min), maxi = lire(champ.max);
    champ.type = 'hidden';   // la valeur reste lue par le formulaire ; le calendrier d'origine n'apparaît plus
    const bouton = creerBouton(champ, CALENDRIER);
    const texte = bouton.querySelector('.sel-texte');
    const maj = () => {
      const d = lire(champ.value);
      texte.textContent = d ? lisible(d) : 'Choisir une date';
      texte.classList.toggle('sel-vide', !d);
      bouton.setAttribute('aria-label', `${titre ? titre + ' : ' : ''}${d ? lisible(d) : 'aucune date choisie'}`);
    };
    champ.addEventListener('change', maj);
    if (champ.form) champ.form.addEventListener('reset', () => setTimeout(maj));
    maj();

    bouton.addEventListener('click', () => {
      const aujourdhui = new Date();
      const choisie = lire(champ.value);
      let vue = new Date((choisie || aujourdhui).getFullYear(), (choisie || aujourdhui).getMonth(), 1);
      const cal = document.createElement('div');
      cal.className = 'cal';
      const dessiner = () => {
        const mois = vue.toLocaleDateString('fr-FR', { month: 'long', year: 'numeric' });
        const decalage = (vue.getDay() + 6) % 7;                       // semaine commençant le lundi
        const jours = new Date(vue.getFullYear(), vue.getMonth() + 1, 0).getDate();
        let cases = '';
        for (let i = 0; i < decalage; i++) cases += '<span></span>';
        for (let j = 1; j <= jours; j++) {
          const d = new Date(vue.getFullYear(), vue.getMonth(), j);
          const interdit = (mini && d < mini) || (maxi && d > maxi);
          const classes = `cal-jour${choisie && iso(d) === iso(choisie) ? ' cal-choisi' : ''}${iso(d) === iso(aujourdhui) ? ' cal-ajd' : ''}`;
          cases += `<button type="button" class="${classes}" data-jour="${iso(d)}" ${interdit ? 'disabled' : ''}>${j}</button>`;
        }
        cal.innerHTML = `
          <div class="cal-tete"><button type="button" class="cal-nav" data-pas="-1" aria-label="Mois précédent">${GAUCHE}</button>
            <b>${mois.charAt(0).toUpperCase() + mois.slice(1)}</b>
            <button type="button" class="cal-nav" data-pas="1" aria-label="Mois suivant">${DROITE}</button></div>
          <div class="cal-semaine">${['L', 'M', 'M', 'J', 'V', 'S', 'D'].map((x) => `<span>${x}</span>`).join('')}</div>
          <div class="cal-grille">${cases}</div>
          <div class="cal-pied"><button type="button" class="cal-lien" data-ajd>Aujourd’hui</button>${champ.required ? '' : '<button type="button" class="cal-lien" data-effacer>Effacer</button>'}</div>`;
      };
      const choisir = (valeur) => { champ.value = valeur; champ.dispatchEvent(new Event('change', { bubbles: true })); fermer(); };
      cal.addEventListener('click', (e) => {
        const jour = e.target.closest('[data-jour]');
        const pas = e.target.closest('[data-pas]');
        if (jour) return choisir(jour.dataset.jour);
        if (pas) { vue = new Date(vue.getFullYear(), vue.getMonth() + Number(pas.dataset.pas), 1); dessiner(); }
        if (e.target.closest('[data-ajd]')) choisir(iso(aujourdhui));
        if (e.target.closest('[data-effacer]')) choisir('');
      });
      dessiner();
      afficher(bouton, titre, cal, true);
    });
  }

  function demarrer(racine = document) {
    racine.querySelectorAll('select').forEach(liste);
    racine.querySelectorAll('input[type="date"]').forEach(date);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', () => demarrer());
  else demarrer();
})();
