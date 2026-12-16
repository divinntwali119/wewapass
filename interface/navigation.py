"""Menu latéral de chaque espace et réglages utiles à tous les gabarits."""
from django.conf import settings
from django.urls import reverse
from django.utils.functional import SimpleLazyObject

ESPACES = {
    'proprietaire': ('Propriétaire', [
        ('mes_engins', 'Mes engins', 'bike'), ('ajouter_engin', 'Ajouter un engin', 'plus')]),
    'conducteur': ('Conducteur', [
        ('mon_statut', 'Mon statut', 'shield-check'), ('mes_controles', 'Mes contrôles', 'history'),
        ('deposer_permis', 'Mon permis', 'file-up'), ('signaler', 'Signaler un abus', 'flag')]),
    'agent': ('Agent de contrôle', [
        ('scanner', 'Scanner', 'scan-line'), ('historique', 'Mes scans', 'history')]),
    'supervision': ('Gestionnaire', [
        ('tableau', 'Tableau de bord', 'layout-dashboard'), ('carte', 'Carte des scans', 'map'),
        ('file_validation', 'Documents à valider', 'file-check'), ('engins', 'Engins', 'bike'),
        ('signalements', 'Signalements', 'flag')]),
}
ROLE_ESPACE = {'proprietaire': 'proprietaire', 'conducteur': 'conducteur', 'agent': 'agent', 'gestionnaire': 'supervision'}


def _code_demo():
    from certification.models import Certificat
    return Certificat.objects.filter(engin__plaque='1234 AB/01').values_list('jeton', flat=True).first() or ''


def menu(request):
    commun = {'mode_demo': settings.MODE_DEMO, 'code_demo': SimpleLazyObject(_code_demo)}
    cle = request.path.strip('/').split('/')[0]
    if cle not in ESPACES or not request.user.is_authenticated:
        return commun
    role, liens = ESPACES[cle]
    racine = reverse(liens[0][0])
    entrees = []
    for nom, libelle, icone in liens:
        url = reverse(nom)
        actif = request.path == url or (url != racine and request.path.startswith(url))
        entrees.append({'url': url, 'libelle': libelle, 'icone': icone, 'actif': actif})
    roles = []
    if settings.MODE_DEMO:
        roles = [{'libelle': r, 'url': reverse('demo', args=[k]), 'actif': k == request.user.role}
                 for k, r in (('proprietaire', 'Propriétaire'), ('conducteur', 'Conducteur'),
                              ('agent', 'Agent de contrôle'), ('gestionnaire', 'Gestionnaire'))]
    return {**commun, 'menu': entrees, 'roles': roles, 'role': role, 'utilisateur': request.user.nom_complet}
