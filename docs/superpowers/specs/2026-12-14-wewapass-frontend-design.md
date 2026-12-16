# Wewa Pass : conception du frontend (V1, données fictives)

Date : 2026-12-14. Approche validée par Divin (option A), puis travail en autonomie à sa demande.

## Intention
Une démonstration cliquable de Wewa Pass pour l'administration et les associations de wewas.
Le backend (comptes, base de données, signature du QR) viendra ensuite, sur les mêmes pages.

## Approches envisagées
- **A. Pages Django + données fictives (retenue)** : le backend remplace les données sans refaire les écrans.
- B. Maquettes HTML : plus rapides, mais à reconvertir.
- C. React séparé : utile au futur scan hors ligne, mais demande une API et s'écarte du briefing.

## Design
Repris de SKooL : neutres (blanc, gris, noir encre), Inter, menu latéral, cartes à bord fin, clair et sombre.
Décision : actions en noir ; rouge, orange et vert réservés au statut d'un engin (toujours avec un mot et une icône).

## Écrans
Accueil, inscription, connexion, vérification `/v/<code>/` ; espaces propriétaire, conducteur, agent, gestionnaire
(voir le briefing). Carte en direct des scans avec filtres et alerte moto volée.

## Hors périmètre
Vrais comptes et droits d'accès, base de données, QR signé, PDF (page imprimable à la place), SMS, paiements.
Les données sont en mémoire et reviennent à zéro au redémarrage.

## Choix différents du briefing
Tailwind compilé et bibliothèques copiées dans `static/` (pas de CDN) : la démo marche sans Internet,
sauf le fond de carte OpenStreetMap.
