"""Chaque vue vérifie le rôle de la personne connectée."""
from functools import wraps

from django.contrib import messages
from django.contrib.auth.views import redirect_to_login
from django.shortcuts import redirect

ACCUEIL = {'proprietaire': 'mes_engins', 'conducteur': 'mon_statut', 'agent': 'scanner', 'gestionnaire': 'tableau'}


def role_requis(*roles):
    """Le gestionnaire peut aussi tout consulter côté supervision ; les autres rôles restent chez eux."""
    def decorateur(vue):
        @wraps(vue)
        def enveloppe(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect_to_login(request.get_full_path())
            if request.user.role not in roles:
                messages.error(request, 'Cet espace n’est pas ouvert à votre rôle.')
                return redirect(ACCUEIL[request.user.role])
            return vue(request, *args, **kwargs)
        return enveloppe
    return decorateur
