# Briefing de développement : appli administrative wewas et tricycles (V1)

Dec 14, 2026 · @Divin

Ce document est fait pour être donné tel quel à Claude Code. Nom de code provisoire : **Wewa Pass** (dossier `wewapass`). Il s'appuie sur le document d'idées du même jour.

## Objectif

Un conducteur de wewa ou de tricycle à Kinshasa doit aujourd'hui gérer seul plusieurs papiers (permis, vignette, assurance, contrôle technique, autorisation de transport, taxes de la ville), sans savoir ce qui manque ni quand ça expire, et il perd du temps à chaque contrôle.

L'appli enlève ces tâches administratives :

- **Un seul dossier** par moto et par conducteur, avec tous les documents et leurs dates.
- **Une liste claire** de ce qui manque ou expire bientôt, au lieu de deviner.
- **Des rappels automatiques** avant chaque expiration.
- **Un QR unique** sur la moto : l'agent scanne au lieu de fouiller les papiers, et voit vert, orange ou rouge avec la raison.
- **Une validation en ligne** des documents par un gestionnaire, au lieu de files d'attente.
- **Un historique des contrôles**, qui protège le conducteur en règle contre les tracasseries.

## Ce qu'on livre aujourd'hui (V1)

Une application web Django qui marche de bout en bout sur une machine locale, puis sur Render :

1. Inscription et connexion par numéro de téléphone et mot de passe, avec quatre rôles : conducteur, propriétaire, agent de contrôle, gestionnaire.
2. Enregistrement d'un engin (moto ou tricycle) par son propriétaire, et affectation d'un conducteur.
3. Dépôt des documents (photo ou PDF, numéro, date d'émission, date d'expiration) pour l'engin et pour le conducteur.
4. Validation ou rejet des documents par le gestionnaire, avec un motif.
5. Calcul automatique du statut de l'engin : vert, orange ou rouge.
6. Génération d'un QR signé par engin, et d'une carte PDF imprimable avec ce QR.
7. Page de vérification publique quand on scanne le QR.
8. Écran de scan pour l'agent, qui enregistre chaque contrôle.
9. Rappels d'expiration (commande planifiée), avec un envoi SMS simulé dans la console pour la V1.
10. Tableau de bord du gestionnaire : engins par statut et par district, documents en attente, contrôles du jour, et carte en temps réel de tous les scans.

**Hors V1 :** paiement mobile money, amendes, USSD, vrai envoi de SMS, connexion avec les systèmes de la province, assureurs, biométrie. Voir la dernière section.

## Utilisateurs et parcours

### Propriétaire

1. Crée son compte.
2. Ajoute un engin : type, plaque, numéro de châssis, marque, couleur, district.
3. Affecte un conducteur par son numéro de téléphone (le conducteur doit avoir un compte).
4. Dépose les documents de l'engin.
5. Voit l'état de chacun de ses engins, télécharge la carte PDF avec le QR.
6. Peut déclarer un engin volé : il passe en rouge « volé » partout.

### Conducteur

1. Crée son compte et dépose son permis et sa photo.
2. Voit l'engin qu'il conduit, son statut et la liste de ce qui manque ou expire.
3. Voit l'historique de ses contrôles.
4. Reçoit les rappels.

### Gestionnaire (administration ou association)

1. Voit la file des documents à valider, ouvre le fichier, valide ou rejette avec un motif.
2. Consulte le tableau de bord.
3. Peut suspendre un engin avec un motif.

### Agent de contrôle

1. Se connecte, ouvre l'écran de scan sur son téléphone.
2. Scanne le QR : voit la photo du conducteur affecté, le statut, la liste des documents en défaut.
3. Le contrôle est enregistré avec son nom, l'heure et la position si le téléphone la donne.

### Public (passager)

Scanne le QR et voit seulement : type d'engin, plaque, prénom et photo du conducteur, et « en règle » ou « pas en règle ». Aucun numéro de document, aucune adresse.

## Modèles de données

Apps Django : `comptes`, `engins`, `documents`, `certification`, `controles`, `notifications`, `tableau`.

### comptes

- **Utilisateur** (modèle personnalisé, `AbstractUser`) : `telephone` (unique, identifiant de connexion, format +243), `nom`, `postnom`, `prenom`, `role` (conducteur, proprietaire, agent, gestionnaire), `photo`, `district` (Lukunga, Tshangu, Mont-Amba, Funa), `date_creation`.
- **ProfilAgent** : `utilisateur`, `matricule`, `service` (police, PCR, division des transports), `actif`.

### engins

- **Engin** : `type` (moto, tricycle), `plaque`, `numero_chassis` (unique), `marque`, `couleur`, `district`, `proprietaire` (FK Utilisateur), `est_vole` (bool), `suspendu` (bool), `motif_suspension`, `date_creation`.
- **Affectation** : `engin`, `conducteur`, `date_debut`, `date_fin` (nulle tant qu'elle est en cours). Une seule affectation en cours par engin : contrainte en base.

### documents

- **TypeDocument** : `code`, `libelle`, `porte_sur` (engin ou conducteur), `s_applique_a` (moto, tricycle, les deux), `obligatoire`, `duree_validite_mois` (nulle si sans expiration), `actif`.
- **Document** : `type`, `engin` (nullable), `conducteur` (nullable), `numero`, `date_emission`, `date_expiration`, `fichier`, `statut` (soumis, valide, rejete), `motif_rejet`, `valide_par`, `valide_le`, `date_depot`. Contrainte : soit `engin`, soit `conducteur`, selon `type.porte_sur`.

Types à charger au départ (fixture), à confirmer auprès de l'administration : permis de conduire (conducteur), vignette, assurance, contrôle technique, autorisation de transport, taxe de numérotation, taxe de stationnement, fiche de renseignement (engin).

### certification

- **Certificat** : `engin` (OneToOne), `version` (entier, augmente si on révoque et réémet), `emis_le`, `jeton` (chaîne signée stockée pour l'impression).

Le statut n'est pas stocké dans le QR. Il est calculé au moment du scan.

### controles

- **Controle** : `engin`, `agent`, `conducteur_present` (affecté au moment du scan), `scanne_le`, `latitude`, `longitude`, `statut_constate` (vert, orange, rouge), `motifs` (JSON : liste des documents en défaut), `hors_ligne` (bool, rempli à la synchronisation).
- **Signalement** : `auteur`, `engin`, `controle` (nullable), `type` (vol, abus de contrôle, autre), `description`, `cree_le`, `traite` (bool).

### notifications

- **Rappel** : `document`, `seuil_jours` (30, 7, 1), `canal` (sms, interne), `envoye_le`. Contrainte unique (`document`, `seuil_jours`) pour ne jamais envoyer deux fois.

### Journal

- **JournalAudit** : `acteur`, `action` (validation, rejet, suspension, déclaration de vol, émission de certificat), `objet_type`, `objet_id`, `details` (JSON), `cree_le`. Écrit pour chaque action sensible.

## Règle de statut

Une fonction pure `calculer_statut(engin, date)` dans `certification/services.py`, avec des tests :

- **Rouge** si l'engin est volé ou suspendu, s'il n'a pas de conducteur affecté, ou si un document obligatoire (de l'engin ou du conducteur affecté) manque, n'est pas validé ou est expiré.
- **Orange** si tout est en règle mais qu'un document obligatoire expire dans 30 jours ou moins.
- **Vert** sinon.

Elle renvoie le statut et la liste des motifs, par exemple « Assurance expirée le 02/12/2026 » ou « Contrôle technique manquant ».

## QR signé

- Contenu signé : `{"e": id_engin, "v": version, "t": date d'émission}`.
- Signature Ed25519 avec la bibliothèque `cryptography`. La clé privée est dans une variable d'environnement, jamais dans le dépôt. La clé publique est servie à l'écran de l'agent.
- Jeton = contenu et signature encodés en base64url. Le QR contient l'adresse `https://<domaine>/v/<jeton>`.
- À chaque scan, le serveur vérifie la signature et que la version est la version en cours. Un jeton d'une ancienne version affiche « certificat révoqué ».
- Un faux QR (signature invalide) affiche « QR non reconnu » et est enregistré.
- Génération de l'image avec `segno`, carte PDF avec `weasyprint` (format carte, nom, plaque, photo, QR, couleur du district).

## Écrans

Django templates, HTMX pour les actions sans rechargement, Tailwind via CDN pour aller vite. Mobile d'abord, en français, couleurs rouge, blanc, noir.

- **Accueil** public : à quoi sert l'appli, connexion, inscription.
- **Inscription / connexion** par téléphone.
- **Mon espace** (selon le rôle).
- **Propriétaire** : liste de mes engins avec pastille de statut, fiche engin (documents, conducteur, QR, boutons « changer de conducteur », « déclarer volé »), formulaire d'ajout d'engin, formulaire de dépôt de document.
- **Conducteur** : mon statut en grand, liste « à faire » (documents manquants ou bientôt expirés), mes contrôles.
- **Gestionnaire** : file de validation, fiche document avec aperçu du fichier, tableau de bord, liste des signalements.
- **Agent** : bouton « Scanner », résultat en plein écran (vert, orange, rouge, photo, motifs), historique de ses scans.
- **Vérification publique** `/v/<jeton>`.

Le scan utilise la caméra du téléphone avec la bibliothèque JavaScript `html5-qrcode`.

## Carte en temps réel des scans

Le gestionnaire voit sur une carte de Kinshasa chaque scan au moment où il est fait : un point vert, orange ou rouge, avec l'agent, l'heure, la plaque et les motifs.

### Données enregistrées à chaque scan

- Position GPS (latitude, longitude) prise par le navigateur de l'agent avec `navigator.geolocation`, et sa précision en mètres (champ `precision_m` sur `Controle`).
- Heure du téléphone et heure de réception par le serveur.
- Agent, engin, statut constaté, motifs.
- District : celui de l'agent en V1, puis déduit de la position quand les limites des communes seront chargées.
- Si l'agent refuse la localisation, le scan est enregistré quand même, marqué « sans position », et compté à part sur le tableau de bord.

### Écran carte (`/supervision/carte/`)

- Fond OpenStreetMap avec Leaflet, centré sur Kinshasa.
- Points colorés selon le statut, regroupés quand ils sont nombreux (Leaflet.markercluster).
- Clic sur un point : plaque, photo du conducteur, agent, heure, motifs, lien vers la fiche de l'engin.
- Filtres : période (dernière heure, aujourd'hui, 7 jours, dates libres), statut, district, agent, type d'engin, QR non reconnus.
- Compteurs au-dessus de la carte pour la période filtrée : scans, verts, orange, rouges, QR non reconnus.
- Mode « en direct » : les nouveaux scans apparaissent sans recharger la page, et le dernier clignote quelques secondes.
- Fil des 20 derniers scans à côté de la carte.

### Technique temps réel

- **V1, interrogation régulière :** la page appelle toutes les 5 secondes `/api/scans/?depuis=<dernier id>`, qui renvoie les nouveaux scans en GeoJSON. C'est simple, ça marche sur Render sans service en plus, et ça suffit pour quelques gestionnaires connectés.
- **Plus tard, Django Channels :** WebSocket avec Redis. Un signal `post_save` sur `Controle` pousse chaque scan au groupe « supervision ». À faire quand beaucoup de gestionnaires sont connectés en même temps.
- Index en base sur `scanne_le` et sur (`statut_constate`, `scanne_le`). Au plus 2 000 points par requête.

### Protection des données de localisation

- La carte est réservée au rôle gestionnaire, et chaque ouverture est inscrite dans `JournalAudit`.
- Elle montre la position de l'agent au moment du scan, pas un suivi continu : l'appli ne prend jamais la position en dehors d'un scan.
- La page publique et l'espace conducteur ne montrent jamais la carte des scans.
- Les positions précises sont gardées 12 mois (durée à confirmer avec l'administration), puis arrondies au district pour les statistiques.
- Les agents sont informés, dans l'appli, que leur position est enregistrée à chaque scan.

### Fonctionnalités voisines proposées

- **Alerte moto volée (facile, peut entrer en V1) :** quand un engin déclaré volé est scanné, le gestionnaire reçoit une alerte avec sa position sur la carte.
- **Carte de chaleur (plus tard) :** les zones et les heures où il y a le plus de rouges, pour placer les contrôles là où ils servent.
- **Alerte d'anomalie (plus tard) :** un agent qui marque beaucoup plus de rouges que la moyenne, ou qui scanne loin de sa zone, est signalé au gestionnaire pour repérer les abus.

## Pile technique

- Python 3.12, Django 5, PostgreSQL (SQLite accepté en local).
- `django-environ` pour la configuration, `cryptography`, `segno`, `weasyprint`, `pillow`.
- Stockage des fichiers : disque local en V1, stockage objet plus tard.
- Tâches planifiées : une commande `python manage.py envoyer_rappels`, lancée chaque jour par une tâche cron de Render.
- SMS : une interface `EnvoyeurSMS` avec une implémentation console en V1. Le vrai fournisseur sera branché plus tard sans toucher au reste.
- Tests : `pytest-django`.
- Déploiement : Render (service web + PostgreSQL + cron).

## Sécurité et données personnelles

- Chaque vue vérifie le rôle et la propriété de l'objet (un propriétaire ne voit que ses engins).
- Les fichiers déposés : types autorisés (jpg, png, pdf), taille maximale 5 Mo, servis uniquement aux personnes autorisées.
- La page publique n'affiche jamais de numéro de document ni de téléphone.
- Toute action sensible écrit dans `JournalAudit`.
- Clé privée de signature et `SECRET_KEY` en variables d'environnement.
- Mots de passe : validateurs Django par défaut.

## Étapes de développement, dans l'ordre

Chaque étape se termine par des tests qui passent et un commit.

1. **Projet et comptes :** créer le projet `wewapass`, l'utilisateur personnalisé avec connexion par téléphone, les rôles, l'inscription et la connexion, la mise en page de base.
2. **Engins et affectations :** modèles, ajout d'engin, affectation d'un conducteur, contrainte « une affectation en cours ».
3. **Documents :** `TypeDocument` avec la fixture, dépôt de document, file de validation du gestionnaire, validation et rejet avec journal.
4. **Règle de statut :** `calculer_statut` avec des tests pour chaque cas (vert, orange, rouge, volé, suspendu, sans conducteur, document expiré).
5. **Certification :** génération des clés (commande `generer_cles`), émission du certificat, jeton signé, image QR, carte PDF.
6. **Vérification :** page publique `/v/<jeton>`, gestion des QR faux et révoqués.
7. **Contrôles :** écran de scan de l'agent, enregistrement du contrôle, historique côté agent et côté conducteur, signalement d'un abus.
8. **Rappels :** commande `envoyer_rappels` (seuils 30, 7, 1 jours), envoyeur SMS console, notifications internes.
9. **Tableau de bord :** compteurs par statut et par district, documents en attente, contrôles du jour, puis la carte en temps réel des scans avec ses filtres et l'alerte moto volée.
10. **Données de démo :** commande `charger_demo` avec 3 propriétaires, 10 engins, des documents dans tous les états.
11. **Déploiement :** fichier `render.yaml`, variables d'environnement, cron des rappels.

**Fini pour aujourd'hui** quand : un propriétaire ajoute une moto et ses documents, le gestionnaire les valide, la carte PDF sort avec le QR, l'agent scanne et voit le bon statut, et le contrôle apparaît dans l'historique du conducteur et, dans les 5 secondes, sur la carte du gestionnaire.

## Ce qui attend plus tard

- **Scan hors ligne pour l'agent :** application web installable (PWA) qui vérifie la signature dans le téléphone et garde une liste des statuts mise à jour à chaque connexion.
- **Paiement des taxes et des amendes par mobile money**, avec reçu par SMS et argent versé sur un compte officiel.
- **USSD** pour les conducteurs sans smartphone.
- **Vrai envoi de SMS** par un fournisseur local.
- **Amendes numériques** émises par l'agent, contestation par le conducteur.
- **Espace association** pour inscrire les membres et leur envoyer des messages.
- **Vérification des polices d'assurance** directement auprès des assureurs.
- **Transfert de propriété** lors d'une vente.
- **Connexion avec l'identification numérique de la province** (plaque à QR lancée en novembre 2026), une fois un accord signé.

## Point à garder en tête

Tant qu'aucun accord n'est signé avec l'Hôtel de ville ou la Division provinciale des transports, le statut affiché par l'appli n'a pas de valeur officielle. La V1 sert de démonstration à présenter à l'administration et aux associations de wewas. La page publique et la carte doivent porter la mention « Démonstration, sans valeur officielle » jusque-là.

## Message de départ pour Claude Code

À coller au début de la session :

```
Lis le briefing ci-dessous en entier. Construis la V1 de Wewa Pass en Django en suivant les étapes dans l'ordre. Pour chaque étape : écris les tests d'abord, fais-les passer, puis fais un commit. Interface en français, mobile d'abord. Ne passe pas à l'étape suivante tant que les tests de l'étape ne passent pas. Commence par l'étape 1 et montre-moi la structure du projet avant d'écrire le code.
```
