"""Accès aux données pour les vues : l'ORM Django, rendu sous la forme de dictionnaires que les gabarits lisent.

Les vues ne passent que par les fonctions publiques d'ici : c'est la couture entre l'interface et la base.
"""
import random
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from certification import emission
from certification.services import TypeDocument as Regle
from certification.services import calculer_statut, etat_document
from comptes.models import DISTRICTS, Utilisateur, journaliser, normaliser_telephone, telephone_lisible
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
        'motif_suspension': e.motif_suspension,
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
    emission.emettre(e, acteur)
    return engin_brut(e.id)


def affecter(engin_id, telephone, acteur=None):
    """Renvoie (conducteur, erreur). Un propriétaire ne retire pas le conducteur d’un autre."""
    normalise = normaliser_telephone(telephone)
    cond = Utilisateur.objects.filter(telephone=normalise, role='conducteur').first() if normalise else None
    if not cond:
        return None, 'Aucun conducteur inscrit avec ce numéro. Il doit d’abord créer son compte.'
    engin = Engin.objects.get(id=engin_id)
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
