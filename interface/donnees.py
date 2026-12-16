"""Accès aux données pour les vues : l'ORM Django, rendu sous la forme de dictionnaires que les gabarits lisent.

Les vues ne passent que par les fonctions publiques d'ici : c'est la couture entre l'interface et la base.
"""
import random
from datetime import date, datetime, time, timedelta

from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Count, Q
from django.urls import reverse
from django.utils import timezone

from certification import emission
from certification.services import TypeDocument as Regle
from certification.services import calculer_statut, etat_document
from comptes.models import DISTRICTS, ProfilAgent, Utilisateur, journaliser, normaliser_telephone, telephone_lisible
from controles.lieux import POSTES, poste_proche
from controles.models import Controle, Signalement
from documents.models import Document, TypeDocument
from engins.models import Affectation, Engin

__all__ = ['DISTRICTS', 'POSTES']


def aujourd_hui():
    return timezone.localdate()


# --- Types de documents -----------------------------------------------------

def types():
    """Les types actifs, sous la forme que la règle de statut attend."""
    return [Regle(t.code, t.libelle, t.porte_sur, t.feminin)
            for t in TypeDocument.objects.filter(actif=True, obligatoire=True)]


def types_a_deposer():
    return list(TypeDocument.objects.filter(actif=True))


# --- Conversions ------------------------------------------------------------

def personne(u):
    if not u:
        return None
    return {'id': u.id, 'prenom': u.prenom, 'nom': u.nom, 'telephone': u.telephone_lisible}


def _doc(d):
    return {
        'id': d.id, 'type': d.type.code, 'engin': d.engin_id, 'conducteur': d.conducteur_id, 'statut': d.statut,
        'numero': d.numero, 'emission': d.date_emission, 'expiration': d.date_expiration, 'motif_rejet': d.motif_rejet,
        'depose_le': d.date_depot, 'a_fichier': bool(d.fichier), 'nom_fichier': d.fichier.name.rsplit('/', 1)[-1] if d.fichier else '',
    }


def _engin(e, affectation=None):
    """Un engin sous forme de dictionnaire. `affectation` : l'affectation en cours déjà chargée, sinon None."""
    return {
        'id': e.id, 'plaque': e.plaque, 'type': e.type, 'marque': e.marque, 'couleur': e.couleur, 'district': e.district,
        'chassis': e.numero_chassis, 'proprietaire': e.proprietaire_id, 'vole': e.est_vole, 'suspendu': e.suspendu,
        'motif_suspension': e.motif_suspension, 'dossier': e.dossier, 'motif_refus': e.motif_refus,
        'conducteur': affectation.conducteur_id if affectation else None,
        'affecte_le': affectation.date_debut if affectation else None,
        'code': getattr(getattr(e, 'certificat', None), 'jeton', ''),
    }


def _en_cours(qs):
    return qs.filter(date_fin__isnull=True)


def _engins_complets(qs):
    qs = qs.select_related('proprietaire', 'certificat').order_by('id')
    liste = list(qs)
    en_cours = {a.engin_id: a for a in _en_cours(Affectation.objects.filter(engin__in=liste)).select_related('conducteur')}
    return [(e, en_cours.get(e.id)) for e in liste]


def _documents_de(engins_aff):
    """Tous les documents utiles à ces engins, en deux requêtes : {('engin', id): [...], ('conducteur', id): [...]}."""
    ids_engins = [e.id for e, _ in engins_aff]
    ids_cond = [a.conducteur_id for _, a in engins_aff if a]
    par = {}
    docs = Document.objects.filter(engin__in=ids_engins).select_related('type') | \
        Document.objects.filter(conducteur__in=ids_cond).select_related('type')
    for d in docs.order_by('id'):
        cle = ('engin', d.engin_id) if d.engin_id else ('conducteur', d.conducteur_id)
        par.setdefault(cle, []).append(_doc(d))
    return par


def _fiche(e, affectation, docs_par, regles):
    brut = _engin(e, affectation)
    conducteur = affectation.conducteur if affectation else None
    docs_e = docs_par.get(('engin', e.id), [])
    docs_c = docs_par.get(('conducteur', brut['conducteur']), []) if conducteur else []
    statut, motifs = calculer_statut(brut, personne(conducteur), docs_e, docs_c, regles, aujourd_hui())
    return {**brut, 'statut': statut, 'motifs': motifs, 'conducteur_info': personne(conducteur),
            'proprietaire_info': personne(e.proprietaire)}


# --- Lecture ----------------------------------------------------------------

def liste_engins(proprietaire=None):
    qs = Engin.objects.all()
    if proprietaire:
        qs = qs.filter(proprietaire_id=proprietaire)
    complets = _engins_complets(qs)
    docs, regles = _documents_de(complets), types()
    return [_fiche(e, a, docs, regles) for e, a in complets]


def engin_brut(engin_id, proprietaire=None):
    """L'engin sous forme de dictionnaire, ou None. `proprietaire` : ne renvoie que ses engins."""
    qs = Engin.objects.filter(id=engin_id)
    if proprietaire:
        qs = qs.filter(proprietaire_id=proprietaire)
    complets = _engins_complets(qs)
    return _engin(*complets[0]) if complets else None


def fiche(engin):
    """Un engin (dictionnaire) avec son statut calculé, prêt à afficher."""
    e = Engin.objects.select_related('proprietaire', 'certificat').get(id=engin['id'])
    complets = [(e, _en_cours(Affectation.objects.filter(engin=e)).select_related('conducteur').first())]
    return _fiche(e, complets[0][1], _documents_de(complets), types())


def resoudre_code(jeton):
    """(engin, etat) : etat vaut 'ok', 'revoque' ou 'inconnu'. L'engin n'est rendu que si le QR est valable."""
    certificat, etat = emission.verifier(jeton)
    if etat != 'ok':
        return None, etat
    return engin_brut(certificat.engin_id), 'ok'


def engin_par_code(jeton):
    return resoudre_code(jeton)[0]


def engin_du_conducteur(conducteur_id):
    a = _en_cours(Affectation.objects.filter(conducteur_id=conducteur_id)).first()
    return fiche({'id': a.engin_id}) if a else None


def pieces(engin):
    """Une ligne par document attendu : état, dernière pièce déposée."""
    docs_e = [_doc(d) for d in Document.objects.filter(engin_id=engin['id']).select_related('type').order_by('id')]
    docs_c = ([_doc(d) for d in Document.objects.filter(conducteur_id=engin['conducteur']).select_related('type').order_by('id')]
              if engin['conducteur'] else [])
    lignes = []
    for t in types():
        docs = docs_e if t.porte_sur == 'engin' else docs_c
        niveau, message = etat_document(t, docs, aujourd_hui())
        du_type = [d for d in docs if d['type'] == t.code]
        valides = [d for d in du_type if d['statut'] == 'valide']
        piece = (max(valides, key=lambda d: d['expiration'] or aujourd_hui().replace(year=9999)) if valides
                 else (du_type[-1] if du_type else None))
        lignes.append({'type': t, 'niveau': niveau, 'message': message, 'piece': piece,
                       'en_attente': any(d['statut'] == 'soumis' for d in du_type)})
    return lignes


def _habiller(d):
    sujet = d.engin.plaque if d.engin_id else d.conducteur.nom_complet
    return {**_doc(d), 'libelle': d.type.libelle, 'sujet': sujet,
            'engin_info': {'id': d.engin_id, 'plaque': d.engin.plaque} if d.engin_id else None}


def a_valider():
    return [_habiller(d) for d in Document.objects.filter(statut='soumis').select_related('type', 'engin', 'conducteur')]


def document(doc_id):
    d = Document.objects.filter(id=doc_id).select_related('type', 'engin', 'conducteur').first()
    return _habiller(d) if d else None


def habiller_document(d):
    return d


def document_modele(doc_id):
    return Document.objects.select_related('type', 'engin', 'conducteur').filter(id=doc_id).first()


def _controle(c):
    return {
        'id': c.id, 'engin': c.engin_id, 'plaque': c.engin.plaque if c.engin_id else 'QR non reconnu',
        'type_engin': c.engin.type if c.engin_id else '', 'conducteur': c.conducteur_present_id,
        'conducteur_nom': c.conducteur_present.nom_complet if c.conducteur_present_id else '',
        'agent': c.agent.nom_complet if c.agent_id else '', 'agent_id': c.agent_id, 'quand': c.scanne_le,
        'lat': c.latitude, 'lon': c.longitude, 'precision': c.precision_m, 'district': c.district, 'lieu': c.lieu,
        'statut': c.statut_constate, 'motifs': c.motifs, 'vole': c.est_vole,
    }


def _controles_qs():
    return Controle.objects.select_related('engin', 'conducteur_present', 'agent')


def controle(controle_id):
    c = _controles_qs().filter(id=controle_id).first()
    return _controle(c) if c else None


def liste_controles(engin_id=None, conducteur_id=None, agent_id=None, depuis=None, limite=None):
    qs = _controles_qs().order_by('-scanne_le', '-id')
    if engin_id:
        qs = qs.filter(engin_id=engin_id)
    if conducteur_id:
        qs = qs.filter(conducteur_present_id=conducteur_id)
    if agent_id:
        qs = qs.filter(agent_id=agent_id)
    if depuis:
        qs = qs.filter(scanne_le__gte=depuis)
    return [_controle(c) for c in (qs[:limite] if limite else qs)]


def dernier_controle_id():
    return Controle.objects.order_by('-id').values_list('id', flat=True).first() or 0


def liste_signalements():
    return [{'id': s.id, 'auteur': s.auteur.nom_complet, 'engin': s.engin_id, 'plaque': s.engin.plaque if s.engin_id else '',
             'type': s.get_type_display(), 'description': s.description, 'cree_le': s.cree_le, 'traite': s.traite}
            for s in Signalement.objects.select_related('auteur', 'engin')]


def telephone_deja_pris(telephone):
    return Utilisateur.objects.filter(telephone=telephone).exists()


def chassis_existe(chassis):
    return Engin.objects.filter(numero_chassis__iexact=chassis).exists()


# --- Écriture ---------------------------------------------------------------

def ajouter_engin(donnees, proprietaire, acteur=None):
    e = Engin.objects.create(type=donnees['type'], plaque=donnees['plaque'], numero_chassis=donnees['chassis'],
                             marque=donnees['marque'], couleur=donnees['couleur'], district=donnees['district'],
                             proprietaire_id=proprietaire)
    journaliser(acteur, 'creation_engin', e)
    return engin_brut(e.id)


def affecter(engin_id, telephone, acteur=None):
    """Renvoie (conducteur, erreur). Un propriétaire ne retire pas le conducteur d’un autre."""
    engin = Engin.objects.get(id=engin_id)
    if engin.dossier != 'reconnu':
        return None, 'L’engin doit d’abord être reconnu par le gestionnaire.'
    normalise = normaliser_telephone(telephone)
    cond = (Utilisateur.objects.filter(telephone=normalise, role='conducteur', cree_par_id=engin.proprietaire_id,
                                       is_active=True).first() if normalise else None)
    if not cond:
        return None, 'Aucun de vos conducteurs n’a ce numéro. Créez son compte ci-dessous.'
    autres = _en_cours(Affectation.objects.filter(conducteur=cond)).exclude(engin=engin).select_related('engin')
    if any(a.engin.proprietaire_id != engin.proprietaire_id for a in autres):
        return None, 'Ce conducteur est déjà affecté à l’engin d’un autre propriétaire.'
    jour = aujourd_hui()
    with transaction.atomic():
        _en_cours(Affectation.objects.filter(conducteur=cond)).exclude(engin=engin).update(date_fin=jour)
        actuelle = _en_cours(Affectation.objects.filter(engin=engin)).first()
        if actuelle and actuelle.conducteur_id == cond.id:
            return personne(cond), ''
        if actuelle:
            actuelle.date_fin = jour
            actuelle.save()
        Affectation.objects.create(engin=engin, conducteur=cond, date_debut=jour)
        journaliser(acteur, 'affectation', engin, conducteur=cond.id)
    return personne(cond), ''


def deposer(type_code, engin_id, numero, emission_, expiration, conducteur_id=None, fichier=None, acteur=None):
    t = TypeDocument.objects.get(code=type_code)
    sur_engin = t.porte_sur == 'engin'
    d = Document.objects.create(type=t, engin_id=engin_id if sur_engin else None,
                                conducteur_id=None if sur_engin else conducteur_id, numero=numero,
                                date_emission=emission_, date_expiration=expiration, fichier=fichier or '')
    journaliser(acteur, 'depot_document', d, type=t.code)
    if sur_engin:
        # Un dossier refusé repasse en examen dès que le propriétaire dépose une nouvelle pièce.
        Engin.objects.filter(id=engin_id, dossier='refuse').update(dossier='en_attente', motif_refus='')
    return _doc(d)


def decider(doc_id, valide, motif='', acteur=None):
    d = Document.objects.get(id=doc_id)
    d.statut = 'valide' if valide else 'rejete'
    d.motif_rejet = '' if valide else motif
    d.valide_par = acteur if getattr(acteur, 'pk', None) else None
    d.valide_le = timezone.now()
    d.save()
    journaliser(acteur, 'validation' if valide else 'rejet', d, motif=motif)


def declarer_vol(engin_id, vole, acteur=None):
    e = Engin.objects.get(id=engin_id)
    e.est_vole = vole
    e.save(update_fields=['est_vole'])
    journaliser(acteur, 'declaration_vol' if vole else 'retrait_vol', e)


def suspendre(engin_id, motif, acteur=None):
    """Un motif vide lève la suspension."""
    e = Engin.objects.get(id=engin_id)
    e.suspendu, e.motif_suspension = bool(motif), motif
    e.save(update_fields=['suspendu', 'motif_suspension'])
    journaliser(acteur, 'suspension' if motif else 'fin_suspension', e, motif=motif)


def traiter_signalement(signalement_id):
    Signalement.objects.filter(id=signalement_id).update(traite=True)


def signaler(auteur_id, engin_id, type_, description):
    Signalement.objects.create(auteur_id=auteur_id, engin_id=engin_id, type=type_, description=description)


def enregistrer_controle(jeton, lat, lon, precision, agent, quand=None):
    """Enregistre un scan. Un QR faux ou révoqué est enregistré aussi, avec la raison."""
    brut, etat = resoudre_code(jeton)
    f = fiche(brut) if brut else None
    poste = poste_proche(lat, lon) if lat is not None else None
    if etat == 'revoque':
        statut, motifs = 'inconnu', ['Certificat révoqué']
    elif f:
        statut, motifs = f['statut'], f['motifs']
    else:
        statut, motifs = 'inconnu', ['Signature non reconnue']
    c = Controle.objects.create(
        engin_id=brut['id'] if brut else None, agent=agent, conducteur_present_id=brut['conducteur'] if brut else None,
        scanne_le=quand or timezone.now(), latitude=lat, longitude=lon, precision_m=precision,
        district=poste[1] if poste else (agent.district if agent and agent.district else ''), lieu=poste[0] if poste else '',
        statut_constate=statut, motifs=motifs, est_vole=bool(brut and brut['vole']))
    return _controle(_controles_qs().get(id=c.id))


def position_de_demonstration(rng=random):
    _, _, lat, lon = rng.choice(POSTES)
    return round(lat + rng.uniform(-.0008, .0008), 6), round(lon + rng.uniform(-.0008, .0008), 6)


def simuler_scan(agent):
    """Démonstration de la carte : ajoute un scan toutes les 6 secondes au plus."""
    dernier = Controle.objects.order_by('-scanne_le').values_list('scanne_le', flat=True).first()
    if dernier and timezone.now() - dernier < timedelta(seconds=6):
        return
    e = Engin.objects.select_related('certificat').order_by('?').first()
    if e and hasattr(e, 'certificat'):
        enregistrer_controle(e.certificat.jeton, *position_de_demonstration(), 10, agent)


def agent_infos(user):
    p = getattr(user, 'profil_agent', None)
    return {'nom': user.nom_complet, 'matricule': p.matricule if p else '', 'service': p.get_service_display() if p else '',
            'district': user.district}


def nom_agents():
    return sorted({u.nom_complet for u in Utilisateur.objects.filter(role='agent')})


def controles_filtres(params, limite=5000):
    """Les scans de la carte : période, statut, district, agent, type d'engin. Filtré en base, jamais en Python."""
    from django.db.models import Q
    from django.utils.dateparse import parse_date

    qs = _controles_qs()
    maintenant, jour = timezone.now(), aujourd_hui()
    periode = params.get('periode', 'jour')
    if periode == 'heure':
        qs = qs.filter(scanne_le__gte=maintenant - timedelta(hours=1))
    elif periode == 'jour':
        qs = qs.filter(scanne_le__date=jour)
    elif periode == '7j':
        qs = qs.filter(scanne_le__date__gte=jour - timedelta(days=6))
    elif periode == 'libre':
        du, au = parse_date(params.get('du') or ''), parse_date(params.get('au') or '')
        if du:
            qs = qs.filter(scanne_le__date__gte=du)
        if au:
            qs = qs.filter(scanne_le__date__lte=au)
    if params.get('statut'):
        qs = qs.filter(statut_constate=params['statut'])
    if params.get('district'):
        qs = qs.filter(district=params['district'])
    if params.get('agent'):
        qs = qs.filter(agent_id__in=[u.id for u in Utilisateur.objects.filter(role='agent') if u.nom_complet == params['agent']])
    if params.get('type'):
        qs = qs.filter(engin__type=params['type'])
    return [_controle(c) for c in qs.order_by('-id')[:limite]]


def personne_par_id(user_id):
    return personne(Utilisateur.objects.filter(id=user_id).first()) if user_id else None


# --- Reconnaissance d'un engin par le gestionnaire ---------------------------

def documents_engin_manquants(engin_id):
    """Les motifs qui empêchent de reconnaître l'engin : un document de l'engin manquant, non validé ou expiré."""
    docs = [_doc(d) for d in Document.objects.filter(engin_id=engin_id).select_related('type').order_by('id')]
    manquants = []
    for t in types():
        if t.porte_sur != 'engin':
            continue
        niveau, message = etat_document(t, docs, aujourd_hui())
        if niveau == 'rouge':
            manquants.append(message)
    return manquants


def reconnaitre(engin_id, acteur):
    """Reconnaît l'engin et émet son QR. Renvoie (ok, erreur)."""
    manquants = documents_engin_manquants(engin_id)
    if manquants:
        return False, 'Documents à régler avant : ' + ' ; '.join(manquants) + '.'
    with transaction.atomic():
        e = Engin.objects.select_for_update().get(id=engin_id)
        e.dossier, e.motif_refus, e.reconnu_le, e.reconnu_par = 'reconnu', '', timezone.now(), acteur
        e.save()
        emission.emettre(e, acteur)
        journaliser(acteur, 'engin_reconnu', e)
    return True, ''


def refuser(engin_id, motif, acteur):
    with transaction.atomic():
        e = Engin.objects.select_for_update().get(id=engin_id)
        e.dossier, e.motif_refus, e.reconnu_le, e.reconnu_par = 'refuse', motif, None, None
        e.save()
        journaliser(acteur, 'engin_refuse', e, motif=motif)


# --- Comptes créés par un autre compte --------------------------------------

def _mot_de_passe_invalide(mot_de_passe):
    try:
        validate_password(mot_de_passe)
    except ValidationError as erreur:
        return ' '.join(erreur.messages)
    return ''


def _verifier_identite(prenom, nom, telephone, mot_de_passe):
    """(telephone normalisé, erreurs) pour un compte créé par un autre."""
    erreurs = {c: 'Champ obligatoire.' for c, v in (('prenom', prenom), ('nom', nom), ('mot_de_passe', mot_de_passe)) if not v}
    normalise = normaliser_telephone(telephone)
    if not (telephone or '').strip():
        erreurs['telephone'] = 'Champ obligatoire.'
    elif not normalise:
        erreurs['telephone'] = 'Entrez au moins 9 chiffres, par exemple 820 000 011.'
    elif telephone_deja_pris(normalise):
        erreurs['telephone'] = 'Ce numéro a déjà un compte.'
    if mot_de_passe and 'mot_de_passe' not in erreurs:
        message = _mot_de_passe_invalide(mot_de_passe)
        if message:
            erreurs['mot_de_passe'] = message
    return normalise, erreurs


def creer_conducteur(engin_id, prenom, nom, telephone, mot_de_passe, proprietaire):
    """Le propriétaire crée le compte du conducteur et l'affecte à son engin reconnu. Renvoie (conducteur, erreurs)."""
    engin = Engin.objects.get(id=engin_id)
    if engin.dossier != 'reconnu':
        return None, {'general': 'L’engin doit d’abord être reconnu par le gestionnaire.'}
    normalise, erreurs = _verifier_identite(prenom, nom, telephone, mot_de_passe)
    if erreurs:
        return None, erreurs
    with transaction.atomic():
        cond = Utilisateur.objects.create_user(normalise, mot_de_passe, prenom=prenom, nom=nom, role='conducteur',
                                               district=engin.district, cree_par=proprietaire, doit_changer_mot_de_passe=True)
        journaliser(proprietaire, 'creation_conducteur', cond)
    resultat, erreur = affecter(engin_id, normalise, proprietaire)
    if not resultat:
        return None, {'general': erreur}
    return resultat, {}


def liste_conducteurs(proprietaire_id):
    """Les conducteurs créés par ce propriétaire, avec l'engin qu'ils conduisent."""
    en_cours = {a.conducteur_id: a.engin for a in _en_cours(Affectation.objects.all()).select_related('engin')}
    return [{**personne(u), 'actif': u.is_active, 'doit_changer': u.doit_changer_mot_de_passe,
             'engin': ({'id': en_cours[u.id].id, 'plaque': en_cours[u.id].plaque} if u.id in en_cours else None)}
            for u in Utilisateur.objects.filter(role='conducteur', cree_par_id=proprietaire_id).order_by('prenom', 'nom')]


def agir_sur_compte(auteur, cible_id, role, action, mot_de_passe=''):
    """Réinitialiser le mot de passe, désactiver ou réactiver un compte que `auteur` a créé. Renvoie un message d'erreur ou ''."""
    cible = Utilisateur.objects.filter(id=cible_id, role=role, cree_par_id=auteur.id).first()
    if not cible:
        return 'Compte introuvable.'
    if action == 'reinitialiser':
        message = _mot_de_passe_invalide(mot_de_passe) if mot_de_passe else 'Écrivez le nouveau mot de passe.'
        if message:
            return message
        cible.set_password(mot_de_passe)
        cible.doit_changer_mot_de_passe = True
        cible.save()
        journaliser(auteur, 'reinitialisation_mot_de_passe', cible)
    elif action == 'desactiver':
        cible.is_active = False
        cible.save()
        _en_cours(Affectation.objects.filter(conducteur=cible)).update(date_fin=aujourd_hui())
        journaliser(auteur, 'compte_desactive', cible)
    elif action == 'activer':
        cible.is_active = True
        cible.save()
        journaliser(auteur, 'compte_active', cible)
    else:
        return 'Action inconnue.'
    return ''


# --- Agents de contrôle (créés par le gestionnaire) -------------------------

SERVICES = ProfilAgent.SERVICES


def creer_agent(donnees, gestionnaire):
    """Renvoie (agent, erreurs)."""
    normalise, erreurs = _verifier_identite(donnees['prenom'], donnees['nom'], donnees['telephone'], donnees['mot_de_passe'])
    if not donnees['matricule']:
        erreurs['matricule'] = 'Champ obligatoire.'
    elif ProfilAgent.objects.filter(matricule=donnees['matricule']).exists():
        erreurs['matricule'] = 'Ce matricule existe déjà.'
    if donnees['service'] not in dict(SERVICES):
        erreurs['service'] = 'Choisissez un service.'
    if donnees['district'] not in DISTRICTS:
        erreurs['district'] = 'Choisissez un district.'
    if erreurs:
        return None, erreurs
    with transaction.atomic():
        agent = Utilisateur.objects.create_user(normalise, donnees['mot_de_passe'], prenom=donnees['prenom'], nom=donnees['nom'],
                                                role='agent', district=donnees['district'], cree_par=gestionnaire,
                                                doit_changer_mot_de_passe=True)
        ProfilAgent.objects.create(utilisateur=agent, matricule=donnees['matricule'], service=donnees['service'])
        journaliser(gestionnaire, 'creation_agent', agent)
    return agent, {}


def liste_agents():
    """Chaque agent avec son activité : scans, part de rouges, dernier scan."""
    activite = {r['agent_id']: r for r in Controle.objects.filter(agent__isnull=False).values('agent_id').annotate(
        total=Count('id'), rouges=Count('id', filter=Q(statut_constate__in=('rouge', 'inconnu'))))}
    derniers = {}
    for agent_id, quand in Controle.objects.filter(agent__isnull=False).order_by('scanne_le').values_list('agent_id', 'scanne_le'):
        derniers[agent_id] = quand
    lignes = []
    for u in Utilisateur.objects.filter(role='agent').select_related('profil_agent').order_by('prenom', 'nom'):
        a = activite.get(u.id, {'total': 0, 'rouges': 0})
        p = getattr(u, 'profil_agent', None)
        lignes.append({**personne(u), 'actif': u.is_active, 'doit_changer': u.doit_changer_mot_de_passe, 'district': u.district,
                       'matricule': p.matricule if p else '', 'service': p.get_service_display() if p else '',
                       'scans': a['total'], 'part_rouges': round(100 * a['rouges'] / a['total']) if a['total'] else 0,
                       'dernier_scan': derniers.get(u.id)})
    return lignes


def agir_sur_agent(gestionnaire, agent_id, action, mot_de_passe=''):
    """Le gestionnaire gère tous les agents, y compris ceux créés avant lui (démonstration)."""
    agent = Utilisateur.objects.filter(id=agent_id, role='agent').first()
    if not agent:
        return 'Agent introuvable.'
    if action == 'reinitialiser':
        message = _mot_de_passe_invalide(mot_de_passe) if mot_de_passe else 'Écrivez le nouveau mot de passe.'
        if message:
            return message
        agent.set_password(mot_de_passe)
        agent.doit_changer_mot_de_passe = True
        agent.save()
        journaliser(gestionnaire, 'reinitialisation_mot_de_passe', agent)
    elif action in ('desactiver', 'activer'):
        agent.is_active = action == 'activer'
        agent.save()
        journaliser(gestionnaire, 'compte_active' if agent.is_active else 'compte_desactive', agent)
    else:
        return 'Action inconnue.'
    return ''


# --- Journal d'audit --------------------------------------------------------

LIBELLES_ACTIONS = {
    'creation_engin': 'Engin ajouté', 'depot_document': 'Document déposé', 'validation': 'Document validé',
    'rejet': 'Document rejeté', 'engin_reconnu': 'Engin reconnu', 'engin_refuse': 'Dossier refusé',
    'emission_certificat': 'QR émis', 'affectation': 'Conducteur affecté', 'creation_conducteur': 'Conducteur créé',
    'creation_agent': 'Agent créé', 'reinitialisation_mot_de_passe': 'Mot de passe réinitialisé',
    'compte_desactive': 'Compte désactivé', 'compte_active': 'Compte réactivé', 'ouverture_carte': 'Carte des scans ouverte',
    'declaration_vol': 'Vol déclaré', 'retrait_vol': 'Déclaration de vol retirée',
    'suspension': 'Engin suspendu', 'fin_suspension': 'Suspension levée', 'mot_de_passe_change': 'Mot de passe changé',
}


def journal(limite=200):
    from comptes.models import JournalAudit
    lignes = []
    for j in JournalAudit.objects.select_related('acteur')[:limite]:
        lignes.append({'quand': j.cree_le, 'acteur': j.acteur.nom_complet if j.acteur else 'Système',
                       'role': j.acteur.get_role_display() if j.acteur else '',
                       'action': LIBELLES_ACTIONS.get(j.action, j.action.replace('_', ' ').capitalize()),
                       'objet': f'{j.objet_type} n°{j.objet_id}' if j.objet_type else '', 'details': j.details})
    return lignes


# --- Notifications -----------------------------------------------------------
# Rien n'est stocké à part « vues jusqu'à quand » : la liste se calcule à partir des documents, des engins, des rappels
# et des contrôles, donc elle ne peut jamais être en retard sur la réalité.

def _heure(quand):
    if isinstance(quand, datetime):
        return quand
    return timezone.make_aware(datetime.combine(quand, time(8, 0)))


def notifications(user, limite=50):
    """Les notifications de cette personne, de la plus récente à la plus ancienne."""
    from comptes.models import JournalAudit
    from notifications.models import Rappel

    items = []

    def ajouter(quand, titre, texte, url, icone, niveau='info'):
        items.append({'quand': _heure(quand), 'titre': titre, 'texte': texte, 'url': url, 'icone': icone, 'niveau': niveau})

    def decisions(documents):
        for d in documents:
            sujet = d.engin.plaque if d.engin_id else d.conducteur.nom_complet
            if d.statut == 'valide':
                ajouter(d.valide_le, 'Document validé', f'{d.type.libelle}, {sujet}', '', 'circle-check', 'vert')
            else:
                ajouter(d.valide_le, 'Document rejeté', f'{d.type.libelle}, {sujet}. {d.motif_rejet}'.strip(), '', 'circle-x', 'rouge')

    for r in Rappel.objects.filter(destinataire=user).select_related('document__type', 'document__engin', 'document__conducteur'):
        d = r.document
        sujet = d.engin.plaque if d.engin_id else d.conducteur.nom_complet
        reste = (d.date_expiration - aujourd_hui()).days if d.date_expiration else r.seuil_jours
        ajouter(r.envoye_le, f'{d.type.libelle} : à renouveler', f'{sujet}. Expire dans {max(reste, 0)} jour{"s" if reste > 1 else ""}.',
                reverse('engin', args=[d.engin_id]) if user.role == 'proprietaire' and d.engin_id else '', 'clock', 'orange')

    if user.role == 'proprietaire':
        mes = {e.id: e for e in Engin.objects.filter(proprietaire=user)}
        decisions(Document.objects.filter(engin__in=mes, valide_le__isnull=False).select_related('type', 'engin', 'conducteur')[:40])
        for j in JournalAudit.objects.filter(objet_type='Engin', objet_id__in=list(mes), action__in=('engin_reconnu', 'engin_refuse'))[:20]:
            e = mes[j.objet_id]
            if j.action == 'engin_reconnu':
                ajouter(j.cree_le, 'Engin reconnu', f'{e.plaque} est reconnu : son QR est prêt et vous pouvez ajouter un conducteur.',
                        reverse('engin', args=[e.id]), 'shield-check', 'vert')
            else:
                ajouter(j.cree_le, 'Dossier refusé', f'{e.plaque}. {j.details.get("motif", "")}'.strip(), reverse('engin', args=[e.id]), 'circle-x', 'rouge')
        for c in Controle.objects.filter(engin__in=mes, est_vole=True)[:5]:
            ajouter(c.scanne_le, 'Engin volé scanné', f'{c.engin.plaque} a été scanné{(" : " + c.lieu) if c.lieu else ""}.',
                    reverse('engin', args=[c.engin_id]), 'triangle-alert', 'rouge')
    elif user.role == 'conducteur':
        decisions(Document.objects.filter(conducteur=user, valide_le__isnull=False).select_related('type', 'engin', 'conducteur')[:20])
        for c in Controle.objects.filter(conducteur_present=user).select_related('engin', 'agent')[:20]:
            libelle = dict(Controle.STATUTS).get(c.statut_constate, c.statut_constate)
            ajouter(c.scanne_le, f'Contrôle : {libelle}', f'{c.engin.plaque if c.engin_id else ""}, par {c.agent.nom_complet if c.agent_id else "un agent"}.',
                    reverse('mes_controles'), 'scan-line', 'vert' if c.statut_constate == 'vert' else 'rouge' if c.statut_constate == 'rouge' else 'orange')
    elif user.role == 'gestionnaire':
        for d in Document.objects.filter(statut='soumis').select_related('type', 'engin', 'conducteur')[:30]:
            sujet = d.engin.plaque if d.engin_id else d.conducteur.nom_complet
            ajouter(d.date_depot, 'Document à valider', f'{d.type.libelle}, {sujet}', reverse('fiche_document', args=[d.id]), 'file-check')
        for e in Engin.objects.filter(dossier='en_attente').select_related('proprietaire'):
            ajouter(e.date_creation, 'Engin à examiner', f'{e.plaque}, propriétaire {e.proprietaire.nom_complet}', reverse('engin_supervision', args=[e.id]), 'bike')
        for sg in Signalement.objects.filter(traite=False)[:20]:
            ajouter(sg.cree_le, 'Signalement à traiter', sg.description[:90], reverse('signalements'), 'flag', 'orange')
        for c in Controle.objects.filter(est_vole=True, scanne_le__gte=timezone.now() - timedelta(days=1)).select_related('engin')[:10]:
            ajouter(c.scanne_le, 'Engin volé scanné', f'{c.engin.plaque if c.engin_id else ""}{(" : " + c.lieu) if c.lieu else ""}',
                    reverse('engin_supervision', args=[c.engin_id]) if c.engin_id else '', 'triangle-alert', 'rouge')
    items.sort(key=lambda n: n['quand'], reverse=True)
    vues = user.notifications_vues_le
    for n in items:
        n['nouvelle'] = vues is None or n['quand'] > vues
    return items[:limite]


def nb_notifications_nouvelles(user):
    return sum(1 for n in notifications(user) if n['nouvelle'])


def marquer_notifications_vues(user):
    Utilisateur.objects.filter(id=user.id).update(notifications_vues_le=timezone.now())
