from django.contrib import admin
from django.urls import path

from interface import vues_agent, vues_gestionnaire, vues_notifications, vues_profil, vues_publiques, vues_usagers

urlpatterns = [
    path('', vues_publiques.accueil, name='accueil'),
    path('inscription/', vues_publiques.inscription, name='inscription'),
    path('connexion/', vues_publiques.connexion, name='connexion'),
    path('mot-de-passe/', vues_publiques.changer_mot_de_passe, name='changer_mot_de_passe'),
    path('deconnexion/', vues_publiques.deconnexion, name='deconnexion'),
    path('demo/<str:role>/', vues_publiques.demo, name='demo'),
    path('gestion-interne/', admin.site.urls),
    path('v/<str:code>/', vues_publiques.verification, name='verification'),
    path('notifications/', vues_notifications.centre, name='notifications'),
    path('profil/', vues_profil.profil, name='profil'),
    path('profil/modifier/', vues_profil.modifier, name='modifier_profil'),
    path('profil/photo/<int:pk>/', vues_profil.photo, name='photo_profil'),
    path('manifest.webmanifest', vues_publiques.manifeste, name='manifeste'),
    path('sw.js', vues_publiques.service_worker, name='service_worker'),
    path('hors-ligne/', vues_publiques.hors_ligne, name='hors_ligne'),

    path('proprietaire/', vues_usagers.mes_engins, name='mes_engins'),
    path('proprietaire/ajouter/', vues_usagers.ajouter_engin, name='ajouter_engin'),
    path('proprietaire/engin/<int:pk>/', vues_usagers.engin, name='engin'),
    path('proprietaire/engin/<int:pk>/conducteur/', vues_usagers.changer_conducteur, name='changer_conducteur'),
    path('proprietaire/engin/<int:pk>/nouveau-conducteur/', vues_usagers.ajouter_conducteur, name='ajouter_conducteur'),
    path('proprietaire/conducteurs/', vues_usagers.conducteurs, name='conducteurs'),
    path('proprietaire/engin/<int:pk>/vol/', vues_usagers.vol, name='vol'),
    path('proprietaire/engin/<int:pk>/document/', vues_usagers.deposer_document, name='deposer_document'),
    path('proprietaire/engin/<int:pk>/carte/', vues_usagers.carte_qr, name='carte_qr'),
    path('conducteur/', vues_usagers.mon_statut, name='mon_statut'),
    path('conducteur/controles/', vues_usagers.mes_controles, name='mes_controles'),
    path('conducteur/permis/', vues_usagers.deposer_permis, name='deposer_permis'),
    path('documents/<int:pk>/fichier/', vues_usagers.fichier_document, name='fichier_document'),
    path('conducteur/signaler/', vues_usagers.signaler, name='signaler'),

    path('agent/', vues_agent.scanner, name='scanner'),
    path('agent/resultat/<int:pk>/', vues_agent.resultat, name='resultat'),
    path('agent/historique/', vues_agent.historique, name='historique'),

    path('supervision/', vues_gestionnaire.tableau, name='tableau'),
    path('supervision/documents/', vues_gestionnaire.file_validation, name='file_validation'),
    path('supervision/documents/<int:pk>/', vues_gestionnaire.fiche_document, name='fiche_document'),
    path('supervision/engins/', vues_gestionnaire.engins, name='engins'),
    path('supervision/engins/<int:pk>/', vues_gestionnaire.engin, name='engin_supervision'),
    path('supervision/signalements/', vues_gestionnaire.signalements, name='signalements'),
    path('supervision/agents/', vues_gestionnaire.agents, name='agents'),
    path('supervision/agents/nouveau/', vues_gestionnaire.nouvel_agent, name='nouvel_agent'),
    path('supervision/journal/', vues_gestionnaire.journal, name='journal'),
    path('supervision/carte/', vues_gestionnaire.carte, name='carte'),
    path('api/scans/', vues_gestionnaire.api_scans, name='api_scans'),
]
