"""Espace agent de contrôle."""
from django.http import Http404
from django.shortcuts import redirect, render

from comptes.permissions import role_requis

from . import donnees

agent = role_requis('agent')


def _nombre(texte, mini, maxi):
    try:
        valeur = float(texte)
    except (TypeError, ValueError):
        return None
    return valeur if mini <= valeur <= maxi else None


def _code(saisie):
    """Accepte le code seul ou l'adresse complète lue dans le QR."""
    saisie = saisie.strip().rstrip('/')
    return saisie.rsplit('/', 1)[-1][:400]


@agent
def scanner(request):
    if request.method == 'POST' and _code(request.POST.get('code', '')):
        lat = _nombre(request.POST.get('lat'), -90, 90)
        lon = _nombre(request.POST.get('lon'), -180, 180)
        if lat is None or lon is None:
            lat = lon = None
        controle = donnees.enregistrer_controle(_code(request.POST['code']), lat, lon,
                                                _nombre(request.POST.get('precision'), 0, 100000), request.user)
        return redirect('resultat', controle['id'])
    exemples = {}
    if request.user.role == 'agent':
        from django.conf import settings
        if settings.MODE_DEMO:
            for f in donnees.liste_engins():
                exemples.setdefault(f['statut'], f)
    return render(request, 'agent/scanner.html', {'agent': donnees.agent_infos(request.user), 'exemples': exemples,
                                                  'erreur': request.method == 'POST'})


@agent
def resultat(request, pk):
    c = donnees.controle(pk)
    if not c or c['agent_id'] != request.user.id:
        raise Http404('Contrôle introuvable')
    brut = donnees.engin_brut(c['engin']) if c['engin'] else None
    return render(request, 'agent/resultat.html', {
        'controle': c, 'engin': brut, 'conducteur': donnees.personne_par_id(c['conducteur']),
    })


@agent
def historique(request):
    return render(request, 'agent/historique.html', {
        'controles': donnees.liste_controles(agent_id=request.user.id, limite=30), 'agent': donnees.agent_infos(request.user)})
