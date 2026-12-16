"""Boîte de notifications : ce qui s'est passé pour la personne connectée."""
from django.shortcuts import redirect, render

from . import donnees


def centre(request):
    if not request.user.is_authenticated:
        return redirect('connexion')
    items = donnees.notifications(request.user)
    donnees.marquer_notifications_vues(request.user)   # les « nouvelles » de cette page restent marquées à l'écran
    return render(request, 'notifications.html', {'notifications': items})
