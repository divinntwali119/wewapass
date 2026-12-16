"""Menu latéral de chaque espace et réglages utiles à tous les gabarits."""
from django.conf import settings
from django.urls import reverse
from django.utils.functional import SimpleLazyObject, lazy

ESPACES = {
    'proprietaire': ('Propriétaire', [
        ('mes_engins', 'Mes engins', 'bike'), ('ajouter_engin', 'Ajouter un engin', 'plus'),
        ('conducteurs', 'Mes conducteurs', 'users')]),
    'conducteur': ('Conducteur', [
        ('mon_statut', 'Mon statut', 'shield-check'), ('mes_controles', 'Mes contrôles', 'history'),
        ('deposer_permis', 'Mon permis', 'file-up'), ('signaler', 'Signaler un abus', 'flag')]),
    'agent': ('Agent de contrôle', [
        ('scanner', 'Scanner', 'scan-line'), ('historique', 'Mes scans', 'history')]),
    'supervision': ('Gestionnaire', [
        ('tableau', 'Tableau de bord', 'layout-dashboard'), ('carte', 'Carte des scans', 'map'),
        ('file_validation', 'Documents à valider', 'file-check'), ('engins', 'Engins', 'bike'),
        ('agents', 'Agents de contrôle', 'users'), ('signalements', 'Signalements', 'flag'),
        ('journal', 'Journal', 'clipboard-list')]),
}
# Libellés courts de la barre d'onglets, en bas de l'application installée.
COURT = {'mes_engins': 'Engins', 'ajouter_engin': 'Ajouter', 'conducteurs': 'Conducteurs', 'mon_statut': 'Statut',
         'mes_controles': 'Contrôles', 'deposer_permis': 'Permis', 'signaler': 'Signaler', 'scanner': 'Scanner',
         'historique': 'Mes scans', 'tableau': 'Accueil', 'carte': 'Carte', 'file_validation': 'Documents',
         'engins': 'Engins', 'agents': 'Agents', 'signalements': 'Alertes', 'journal': 'Journal'}
ROLE_ESPACE = {'proprietaire': 'proprietaire', 'conducteur': 'conducteur', 'agent': 'agent', 'gestionnaire': 'supervision'}


def _code_demo():
    from certification.models import Certificat
    return Certificat.objects.filter(engin__plaque='1234 AB/01').values_list('jeton', flat=True).first() or ''


def menu(request):
    commun = {'mode_demo': settings.MODE_DEMO, 'code_demo': SimpleLazyObject(_code_demo)}
    cle = request.path.strip('/').split('/')[0]
    if cle in ('notifications', 'profil') and request.user.is_authenticated:
        cle = ROLE_ESPACE[request.user.role]      # la boîte de notifications s'affiche dans l'espace de la personne
    if cle not in ESPACES or not request.user.is_authenticated:
        return commun
    role, liens = ESPACES[cle]
    racine = reverse(liens[0][0])
    entrees = []
    for nom, libelle, icone in liens:
        url = reverse(nom)
        actif = request.path == url or (url != racine and request.path.startswith(url))
        entrees.append({'url': url, 'libelle': libelle, 'court': COURT.get(nom, libelle), 'icone': icone, 'actif': actif})
    from . import donnees
    nouvelles = lazy(lambda: donnees.nb_notifications_nouvelles(request.user), int)()   # calculé seulement si le gabarit l'affiche
    return {**commun, 'menu': entrees, 'role': role, 'utilisateur': request.user.nom_complet, 'nb_notifications': nouvelles}
