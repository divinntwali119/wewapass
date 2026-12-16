# Appli administrative pour les wewas et tricycles de Kinshasa : idées

Dec 14, 2026 · @Divin

## Résumé

L'idée de départ : chaque moto ou tricycle en règle reçoit dans son espace une certification avec un QR code. L'agent de contrôle le scanne et voit tout de suite si c'est oui ou non.

Un fait change la manière de lancer le projet. Le 16 novembre 2026, le gouverneur Daniel Bumba a lancé une opération d'identification numérique des motocyclistes, avec une plaque sécurisée portant un numéro unique et un QR code, et des gilets de couleur par district. La presse ne dit ni qui fait la partie technique, ni quelles données sont gérées, ni le coût. Le moratoire avant les sanctions n'a pas de date de fin connue.

Donc la meilleure place pour l'appli n'est pas de faire un QR de plus à côté de celui de la province. C'est de devenir l'outil numérique qui fait vivre ce programme : le dossier de chaque moto, les renouvellements, le scan des agents, le paiement des taxes et des amendes, et les statistiques pour la ville. Sans un accord officiel, un QR « en règle » délivré par une entreprise privée n'a aucune valeur pour un agent.

Les cinq idées les plus fortes :

1. **QR signé et vérifiable hors ligne :** l'agent voit vert, orange ou rouge avec la raison exacte, et chaque scan est enregistré avec son nom.
2. **Paiement sans cash :** taxes et amendes payées par mobile money vers le compte de l'administration, avec reçu par SMS.
3. **Rappels avant expiration :** SMS et USSD pour renouveler l'assurance, la vignette ou le contrôle technique avant la date, même sans smartphone.
4. **Lien propriétaire et conducteur :** le propriétaire déclare qui conduit sa moto, et une moto déclarée volée passe en rouge à n'importe quel scan.
5. **Tableau de bord de la ville :** motos en règle par commune, recettes, contrôles et plaintes, en temps réel.

## Le cadre trouvé à Kinshasa

### Documents et taxes d'un taxi-moto

En août 2026, le député provincial Nicolas Wemakoy (Ngaliema) a listé ce qu'un taxi-moto paie chaque année, en demandant la suspension du contrôle technique et de la taxe de numérotation. Ce sont ses chiffres, pas un barème officiel publié.

| Document ou taxe | Montant cité | Fréquence |
| --- | --- | --- |
| Permis de conduire | 45 $ | à l'obtention |
| Vignette | 40 $ | par an |
| Assurance | 125 $ | par an |
| Contrôle technique | 70 $ | par an |
| Autorisation de transport | 75 000 CDF | par an |
| Taxe de numérotation (autocollant) | 85 000 CDF | par an |
| Taxe de stationnement | 156 000 CDF | par an |
| Fiche de renseignement | 15 000 CDF | par an |

À cela s'ajoutent la plaque d'immatriculation et le casque pour le conducteur et le passager, obligatoires depuis 2022, et désormais la plaque à QR et le gilet de l'identification numérique.

### Règles récentes

- **Novembre 2025 :** les taxis-motos ne peuvent faire que de la dépose et reprise sur 11 axes qui mènent au centre-ville, et ils sont interdits à la Gombe. Les tricycles sont interdits sur les grands boulevards (Lumumba, Sendwe, 30 Juin, Triomphal, Kasa-Vubu, entre autres). Sanctions annoncées : 500 000 CDF d'amende, fourrière de 30 jours pour les motos, suspension de l'autorisation de transport pendant 15 jours pour les tricycles.
- **Décembre 2025 :** la presse constate que les tricycles roulent toujours sur le boulevard Lumumba sous les yeux des agents.
- **Janvier 2026 :** grande opération de contrôle des documents de bord (permis, assurance, vignette, contrôle technique) avec environ 3 000 agents. La société civile dénonce le « likasu » (la corruption quotidienne), des tracasseries même pour les conducteurs en règle, et l'absence de numéro vert pour signaler les abus. La DGI lance aussi une nouvelle plaque sécurisée pour les véhicules.
- **Mars 2026 :** moratoire de 45 jours pour que les taxis-motos se mettent en règle. Les conducteurs disent ne pas savoir quels documents acheter ni ce qui sera contrôlé, et parlent d'autocollants achetés puis refusés.
- **Avril 2026 :** l'Assemblée provinciale adopte une proposition d'édit sur les taxis-motos : casque pour le conducteur et le client, pas de vitesse excessive ni d'ivresse, documents en règle, amendes. Sont interdits comme conducteurs les mineurs, les policiers et militaires, les fonctionnaires et les étrangers. Certains passagers ne peuvent pas être transportés (femme enceinte proche du terme, enfant de moins de 12 ans seul, personne ivre, personne âgée seule).
- **16 novembre 2026 :** lancement de l'identification numérique (plaque à QR, gilets par district : Lukunga vert, Tshangu bleu, Mont-Amba rouge, Funa marron ; une carte biométrique et une assurance accident ou décès sont évoquées).
- **18 novembre 2026 :** mesure de courtoisie routière jusqu'en janvier 2027, avec moins de contrôles, et une commission mixte sur les tracasseries.

### Ce qui n'a pas pu être vérifié

- Le texte officiel qui liste les documents exigés pour une moto et pour un tricycle. Je n'ai trouvé que des articles de presse.
- Si l'édit d'avril 2026 a été promulgué par le gouverneur.
- Qui opère techniquement l'identification numérique, ce qu'il en coûte et quelles données sont collectées.
- Les assureurs qui couvrent les motos aujourd'hui et leurs tarifs.
- Le nombre de motos et de tricycles à Kinshasa.
- Les règles propres aux tricycles en dehors de l'autorisation de transport.

## Les idées par acteur

V1 veut dire ce qui doit exister dès un pilote. Plus tard veut dire ce qui vient une fois l'outil adopté.

### Conducteur

**V1**

- Espace personnel avec la photo, le permis, la moto conduite et l'état de chaque document : en règle, expire bientôt, expiré.
- QR de certification affiché dans l'appli, imprimable sur une carte plastifiée, et relié au QR de la plaque.
- Rappels par SMS 30, 7 et 1 jours avant chaque expiration.
- Accès par USSD pour ceux qui n'ont pas de smartphone : vérifier son statut, payer une taxe, recevoir son reçu.
- Historique de ses contrôles : date, lieu, agent, résultat.
- Bouton pour signaler un contrôle abusif, avec le scan déjà relié.

**Plus tard**

- Points de bonne conduite (aucune infraction pendant un an) qui donnent une réduction d'assurance.
- Formation au code de la route en lingala et en vidéo courte, avec attestation dans l'espace.
- Épargne ou micro-crédit pour payer les renouvellements en petites sommes chaque semaine.

### Propriétaire de la moto

**V1**

- Enregistrer ses motos et dire qui conduit chacune, avec la date de début.
- Changer de conducteur en quelques secondes, ce qui protège le propriétaire en cas d'infraction.
- Payer les taxes de plusieurs motos d'un coup.
- Déclarer une moto volée : elle passe en rouge « volée » à tout scan, et l'agent voit qui prévenir.

**Plus tard**

- Suivi du versement journalier du conducteur par mobile money.
- Transfert de propriété dans l'appli lors d'une vente, pour lutter contre la revente de motos volées.
- Traceur GPS en option pour les flottes.

### Agent de contrôle (police, PCR, Division urbaine des transports)

**V1**

- Appli de scan qui marche sans connexion : le QR porte une signature numérique que le téléphone vérifie seul, et la liste des motos volées ou suspendues se met à jour dès qu'il y a du réseau.
- Écran simple : vert, orange ou rouge, la photo du conducteur pour comparer, et la liste des documents en défaut.
- Chaque scan est enregistré avec l'identité de l'agent, l'heure et le lieu. Un agent ne peut pas dire qu'une moto en règle est en défaut sans que ce soit visible.
- Amende numérique : l'agent émet un avis, le conducteur paie par mobile money, le reçu arrive par SMS. L'agent ne touche jamais d'argent.

**Plus tard**

- Lecture automatique de la plaque à la caméra.
- Carte des contrôles pour mieux répartir les agents.

### Administration (Hôtel de ville, Division provinciale des transports, régie des recettes, ministère)

**V1**

- Tableau de bord : motos et tricycles enregistrés, pourcentage en règle par commune et par district, recettes du jour.
- Validation des dossiers en ligne par les services, avec qui a validé quoi.
- Suivi des amendes émises, payées et contestées.
- Gestion des zones : axes interdits aux tricycles, axes en dépose et reprise, avec les règles visibles pour les conducteurs.

**Plus tard**

- Plaintes contre des agents, traitées par la commission mixte, avec les preuves des scans.
- Statistiques d'accidents et de vols pour décider des mesures.
- Connexion avec la DGI pour les plaques et avec les assureurs pour vérifier les polices en direct.

### Assureurs

**V1**

- Vérification automatique : l'assureur confirme qu'une police est valide, ce qui supprime les fausses attestations.

**Plus tard**

- Vente d'assurance dans l'appli, payable par mobile money, avec commission.
- Déclaration d'accident avec photos et position.
- Tarif selon le comportement (points de bonne conduite).

### Associations de motards

**V1**

- Espace de l'association pour inscrire ses membres et voir qui doit se mettre en règle.
- Messages groupés par SMS pour annoncer les nouvelles mesures en langage clair.

**Plus tard**

- Cotisations et caisse de solidarité (accident, maladie) gérées dans l'appli.
- Badge de l'association sur le profil du conducteur.

### Passagers

**V1**

- Scanner le QR de la moto avant de monter pour voir le nom, la photo et si la moto est en règle.

**Plus tard**

- Signaler un comportement dangereux ou un objet oublié.
- Partager son trajet avec un proche, utile la nuit.

## Sécurité du QR et lutte contre la corruption

- Le QR ne contient pas « en règle ». Il contient un identifiant signé par la clé de l'administration. L'appli de l'agent vérifie la signature, puis lit l'état réel. Un faux QR imprimé ne passe pas.
- Une moto peut changer d'état sans changer de QR : il ne faut jamais réimprimer pour un renouvellement.
- La vérification publique (passager) montre moins d'informations que celle de l'agent.
- Chaque action sensible est tracée : validation d'un dossier, scan, amende, annulation.
- Tout paiement va vers un compte officiel. Le reçu porte un numéro que n'importe qui peut vérifier.
- Un numéro vert ou un code USSD pour signaler un abus, relié aux scans.

## Réalités locales à prévoir

- **Connexion faible :** scan hors ligne, USSD et SMS pour les conducteurs, synchronisation quand le réseau revient.
- **Téléphones simples :** tout ce qui compte pour un conducteur doit marcher en USSD.
- **Langues :** français et lingala au minimum, avec des icônes.
- **Électricité :** appli agent légère, qui consomme peu de batterie.
- **Inscription :** points d'enregistrement dans chaque commune et agents mobiles dans les parkings de wewas, avec l'aide des associations.
- **Tricycles :** mêmes fonctions, avec en plus le type de charge et les zones autorisées.

## Modèle économique

Qui paie, par ordre de solidité :

1. **L'administration, par une part des recettes collectées.** C'est le modèle des partenariats public-privé : l'outil fait monter les recettes en coupant les fuites, et une part revient au prestataire. Il faut un contrat signé.
2. **Des frais de service par moto et par an,** inclus dans les frais d'identification.
3. **Les assureurs,** par commission sur les polices vendues dans l'appli.
4. **Les propriétaires de flottes et les entreprises de livraison,** par un abonnement pour le suivi de leurs motos.
5. **Plus tard, des données anonymes** (circulation, accidents) pour la ville ou les urbanistes.

Exemple de calcul, avec des chiffres à vérifier : si 100 000 motos sont enregistrées et que Dunia touche 2 $ par moto et par an, cela fait 200 000 $ par an. Je n'ai pas trouvé de chiffre fiable du nombre de motos à Kinshasa.

## Risques et points sensibles

- **Pas d'accord officiel, pas de valeur.** Seule l'autorité peut dire qu'une moto est en règle. Le projet commence par un contrat ou un protocole d'accord avec l'Hôtel de ville ou la Division provinciale des transports.
- **Un prestataire est peut-être déjà choisi** pour l'identification numérique lancée en novembre 2026. Il faut le savoir avant d'investir, pour se placer en complément ou en sous-traitance.
- **Données personnelles :** photos, identités, adresses et trajets. Le Code du numérique de 2023 encadre ces données en RDC. Il faut stocker en sécurité, limiter qui voit quoi, et garder un journal des accès.
- **Argent public :** chaque franc doit être traçable. C'est aussi une protection pour Dunia.
- **Résistance de ceux qui vivent du « likasu »** : un outil qui supprime le cash au bord de la route dérange. Il faut un soutien politique fort.
- **Exclusion :** des conducteurs sans smartphone ou sans pièce d'identité. L'USSD et les associations répondent à une partie du problème.
- **Changement politique :** un nouveau gouverneur peut changer de priorité. Un contrat écrit et une valeur visible pour les conducteurs réduisent ce risque.
- **Abus de surveillance :** l'outil ne doit pas servir à suivre des personnes sans raison.

## Prochaines étapes

1. Trouver qui gère l'identification numérique (Hôtel de ville, Division provinciale des transports) et s'il y a déjà un prestataire technique.
2. Rencontrer deux ou trois associations de wewas pour comprendre leurs vraies douleurs : contrôles, documents, amendes.
3. Construire une démo courte : espace conducteur, QR signé, appli agent qui marche hors ligne, paiement d'une amende.
4. Présenter la démo à l'administration avec une proposition de pilote dans une commune.
5. Signer un protocole d'accord avant tout lancement public.

## Sources

- [Identification numérique des motocyclistes, novembre 2026 (AllAfrica)](https://fr.allafrica.com/stories/202611180553.html)
- [Mesure de courtoisie routière, novembre 2026 (AllAfrica)](https://fr.allafrica.com/stories/202611200700.html)
- [Synthèse identification et courtoisie, novembre 2026](https://blog.iambeezy.app/fr/motos-taxis-courtoisie-routiere-identification-numerique-kinshasa/)
- [Coûts annuels d'un taxi-moto, août 2026 (ACP)](https://acp.cd/urbain/un-depute-provincial-de-kinshasa-sollicite-la-suspension-du-controle-technique-des-taxis-motos/)
- [Proposition d'édit sur les taxis-motos, avril 2026 (Actualite.cd)](https://actualite.cd/index.php/2026/04/26/apk-adoption-dune-proposition-dedit-sur-la-reglementation-des-taxis-motos)
- [Moratoire de 45 jours, mars 2026 (AllAfrica)](https://fr.allafrica.com/stories/202603300633.html)
- [Contrôle routier de janvier 2026 et critiques (Actualite.cd)](https://actualite.cd/index.php/2026/01/28/controle-routier-kinshasa-routes-degradees-taxes-elevees-une-operation-jugee-inopportune)
- [Nouvelle plaque sécurisée de la DGI, janvier 2026 (AllAfrica)](https://fr.allafrica.com/stories/202601060062.html)
- [Dépose et reprise pour les motos, tricycles bannis des grandes artères, novembre 2025 (Actualite.cd)](https://actualite.cd/index.php/2025/11/25/kinshasa-taxis-motos-limites-la-depose-reprise-tricycles-bannis-des-grandes-arteres)
- [Tricycles toujours sur les grandes artères, décembre 2025 (Actualite.cd)](https://actualite.cd/2025/12/25/transport-kinshasa-les-tricycles-roulent-allegrement-sur-les-grandes-arteres-malgre)
- [Plaque et casque obligatoires, 2022 (Le360)](https://afrique.le360.ma/autres-pays/societe/2022/08/07/38949-rdc-plaque-et-casque-desormais-obligatoires-pour-les-motos-taxis-38949/)
