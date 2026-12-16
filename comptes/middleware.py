"""Un compte créé par quelqu'un d'autre doit choisir son propre mot de passe avant de travailler."""
from django.shortcuts import redirect
from django.urls import reverse

LIBRES = ('/mot-de-passe/', '/deconnexion/', '/static/', '/sw.js', '/manifest.webmanifest', '/hors-ligne/')


class ChangementMotDePasse:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        u = request.user
        if u.is_authenticated and u.doit_changer_mot_de_passe and not request.path.startswith(LIBRES):
            return redirect(reverse('changer_mot_de_passe'))
        return self.get_response(request)
