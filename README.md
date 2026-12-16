# Wewa Pass (démonstration)

```bash
bash lancer.sh
```
Puis ouvrir l’adresse affichée (http://127.0.0.1:8000, ou 8001 si le port est pris ; Internet nécessaire la première fois, et pour le fond de la carte).

## Espaces
| Adresse | Qui |
|---|---|
| `/` | accueil public |
| `/proprietaire/` | mes engins, documents, conducteur, QR, déclaration de vol |
| `/conducteur/` | mon statut, mes contrôles, signaler un abus |
| `/agent/` | scan (caméra, code, ou boutons de démonstration) |
| `/supervision/` | tableau de bord, validation, engins, carte en direct |

## Qui crée quoi
| Compte | Création |
|---|---|
| Propriétaire | Il s'inscrit lui-même (seule inscription publique) |
| Conducteur | Son propriétaire, depuis la fiche d'un engin **reconnu** : téléphone + mot de passe provisoire |
| Agent de contrôle | Le gestionnaire seul (`/supervision/agents/`) |
| Gestionnaire | Pas d'inscription : `ADMIN_TELEPHONE` et `ADMIN_MOT_DE_PASSE` au démarrage, ou `manage.py createsuperuser` |

Un compte créé par quelqu'un d'autre doit choisir son propre mot de passe à sa première connexion. Après 5 mots de passe faux, le numéro est bloqué 10 minutes.

**Parcours d'un engin :** le propriétaire ajoute l'engin et dépose ses documents → le gestionnaire les valide puis **reconnaît** l'engin (le QR n'est émis qu'à ce moment) → le propriétaire crée alors son conducteur. Le gestionnaire voit tout : engins, agents et leur activité, signalements, carte des scans, journal d'audit (`/supervision/journal/`).

## Comptes de démonstration
Au premier lancement, `lancer.sh` crée la base (`db.sqlite3`) et charge des données fictives (3 propriétaires, 10 engins).
Mot de passe de tous les comptes : `demo-wewa-2026`.

| Rôle | Téléphone |
|---|---|
| Propriétaire | +243 810 000 001 (autres : 002, 003) |
| Conducteur | +243 820 000 011 (011 à 017) |
| Agent de contrôle | +243 830 000 001 |
| Gestionnaire | +243 840 000 001 |

En démonstration, les boutons « Voir la démonstration comme » ouvrent ces comptes sans mot de passe.
Pour repartir de zéro : `.venv/bin/python manage.py charger_demo --reinitialiser`.

## Ce que fait le backend
- Comptes par numéro de téléphone (+243), 4 rôles, chaque espace réservé à son rôle ; un propriétaire ne voit que ses engins.
- Base SQLite (Django ORM) : engins, affectations, documents (fichiers JPG, PNG ou PDF, 5 Mo au plus, servis seulement aux personnes autorisées), certificats, contrôles, signalements, rappels, journal d'audit.
- QR signé (Ed25519) : un faux QR donne « QR non reconnu », un ancien QR « Certificat révoqué ». Tous les scans sont enregistrés.
- Rappels d'expiration à 30, 7 et 1 jour : `.venv/bin/python manage.py envoyer_rappels` (les SMS s'écrivent dans la console, pas d'envoi réel). À lancer chaque jour.
- Administration Django : `/gestion-interne/` (créer un super-utilisateur : `manage.py createsuperuser`).

## Variables d'environnement
| Variable | Rôle |
|---|---|
| `DEBUG` | `1` par défaut ; `0` en ligne |
| `SECRET_KEY` | obligatoire quand `DEBUG=0` |
| `CLE_SIGNATURE` | clé des QR, obligatoire quand `DEBUG=0` : `manage.py generer_cles` |
| `MODE_DEMO` | `1` active les entrées de démonstration et la mention « sans valeur officielle » |
| `ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS` | adresses du site, séparées par des virgules |
| `DB_PATH`, `MEDIA_ROOT` | emplacement de la base et des fichiers déposés |

Sur Render, `render.yaml` est prêt. Prévoir un disque persistant pour `DB_PATH` et `MEDIA_ROOT` (ou une base PostgreSQL), sinon les données disparaissent à chaque déploiement. Les SMS réels restent à brancher dans `notifications/sms.py`.

## Caméra sur un téléphone
La caméra et le GPS exigent HTTPS (ou `localhost`). Via l'adresse Wi-Fi du PC, ils sont bloqués.
Déployer sur Render ou utiliser un tunnel HTTPS, avec `ALLOWED_HOSTS`, `SECRET_KEY` et `DEBUG`.

## Modifier le style
`design/entree.css`, puis recompiler :
`npx tailwindcss@3 -c design/tailwind.config.js -i design/entree.css -o static/css/app.css --minify`

## Tests
```bash
.venv/bin/python manage.py test
```
# wewapass
