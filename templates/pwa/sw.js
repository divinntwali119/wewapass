// Service worker de Wewa Pass. Il ne garde jamais de page de l'application (comptes, documents, contrôles) :
// seuls les fichiers statiques (qui ne changent jamais, leur nom contient une empreinte) et une page « hors ligne ».
const VERSION = 'wewa-v1';
const HORS_LIGNE = '/hors-ligne/';

self.addEventListener('install', (event) => {
  event.waitUntil(caches.open(VERSION).then((cache) => cache.add(HORS_LIGNE)).then(() => self.skipWaiting()));
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys()
      .then((noms) => Promise.all(noms.filter((n) => n !== VERSION).map((n) => caches.delete(n))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const requete = event.request;
  if (requete.method !== 'GET') return;
  const url = new URL(requete.url);
  if (url.origin !== self.location.origin) return;

  if (requete.mode === 'navigate') {
    event.respondWith(fetch(requete).catch(() => caches.match(HORS_LIGNE)));
    return;
  }
  if (url.pathname.startsWith('/static/')) {
    event.respondWith(
      caches.match(requete).then((trouve) => trouve || fetch(requete).then((reponse) => {
        if (reponse.ok) {
          const copie = reponse.clone();
          caches.open(VERSION).then((cache) => cache.put(requete, copie));
        }
        return reponse;
      }))
    );
  }
});
