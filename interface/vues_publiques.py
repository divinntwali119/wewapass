from django.conf import settings
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout, update_session_auth_hash
from django.core.cache import cache
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.http import Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from comptes.models import DISTRICTS, Utilisateur, journaliser, normaliser_telephone
from comptes.permissions import ACCUEIL

from . import donnees

PLAQUES_DEMO = ('1234 AB/01', '2087 CD/01', '3311 EF/01')
COMPTES_DEMO = {'proprietaire': '+243810000001', 'conducteur': '+243820000011',
                'agent': '+243830000001', 'gestionnaire': '+243840000001'}


def _delai(ligne):
    """Le retard ou le temps restant, en clair : c'est ce que l'agent et le conducteur retiennent."""
    piece = ligne['piece']
    feminin = ligne['type'].feminin
    if not piece:
        return 'Manquante' if feminin else 'Manquant'
    if not piece['expiration']:
        return 'Sans échéance'
    jours = (piece['expiration'] - donnees.aujourd_hui()).days
    mot = 'jour' if abs(jours) == 1 else 'jours'
    if jours < 0:
        return f'{"Expirée" if feminin else "Expiré"} depuis {-jours} {mot}'
    return f'Expire dans {jours} {mot}' if jours else 'Expire aujourd’hui'


SCENES = {
    'vert': 'Un agent scanne le QR d’une moto rouge ; le conducteur attend, souriant',
    'orange': 'Une agente montre son téléphone au conducteur d’une moto noire',
    'rouge': 'Un agent explique la situation au conducteur d’un tricycle jaune',
}


def accueil(request):
    # L'application installée démarre sur /?source=pwa : une personne déjà connectée arrive directement dans son espace.
    espace = reverse(ACCUEIL[request.user.role]) if request.user.is_authenticated else ''
    if espace and request.GET.get('source') == 'pwa':
        return redirect(espace)
    # Trois engins de démonstration : un par réponse possible (s'ils existent dans la base).
    par_plaque = {e['plaque']: e for e in donnees.liste_engins() if e['plaque'] in PLAQUES_DEMO}
    controles = []
    for plaque in PLAQUES_DEMO:
        engin = par_plaque.get(plaque)
        if not engin:
            continue
        pieces = donnees.pieces(engin)
        controles.append({
            'engin': engin, 'total': len(pieces), 'alt': SCENES.get(engin['statut'], ''),
            'image': f'img/controle-{engin["statut"]}-1280.webp',
            'image_mobile': f'img/controle-{engin["statut"]}-640.webp',
            'valides': [p for p in pieces if p['niveau'] == 'vert'],
            'problemes': [{**p, 'delai': _delai(p)} for p in pieces if p['niveau'] != 'vert'],
        })
    return render(request, 'public/accueil.html', {'controles_demo': controles, 'espace': espace})


def _destination(request, role):
    suivant = request.POST.get('next') or request.GET.get('next') or ''
    if suivant and url_has_allowed_host_and_scheme(suivant, {request.get_host()}, request.is_secure()):
        return redirect(suivant)
    return redirect(ACCUEIL[role])


ESSAIS_MAX, BLOCAGE_SECONDES = 5, 600  # 5 mots de passe faux : le numéro est bloqué 10 minutes


def connexion(request):
    if request.user.is_authenticated and request.method != 'POST':
        return redirect(ACCUEIL[request.user.role])
    erreurs = {}
    if request.method == 'POST':
        telephone, mdp = request.POST.get('telephone', ''), request.POST.get('mot_de_passe', '')
        if not telephone.strip():
            erreurs['telephone'] = 'Champ obligatoire.'
        elif not normaliser_telephone(telephone):
            erreurs['telephone'] = 'Entrez au moins 9 chiffres, par exemple 820 000 011.'
        if not mdp:
            erreurs['mot_de_passe'] = 'Champ obligatoire.'
        if not erreurs:
            cle = f'echecs:{normaliser_telephone(telephone)}'
            if cache.get(cle, 0) >= ESSAIS_MAX:
                erreurs['mot_de_passe'] = f'Trop d’essais. Réessayez dans {BLOCAGE_SECONDES // 60} minutes.'
            else:
                utilisateur = authenticate(request, username=normaliser_telephone(telephone), password=mdp)
                if utilisateur:
                    cache.delete(cle)
                    login(request, utilisateur)
                    return _destination(request, utilisateur.role)
                cache.set(cle, cache.get(cle, 0) + 1, BLOCAGE_SECONDES)
                erreurs['mot_de_passe'] = 'Téléphone ou mot de passe incorrect.'
    return render(request, 'public/connexion.html', {'erreurs': erreurs, 'saisie': request.POST,
                                                     'suivant': request.GET.get('next', '')})


def inscription(request):
    erreurs = {}
    if request.method == 'POST':
        p = request.POST
        prenom, nom, mdp = p.get('prenom', '').strip(), p.get('nom', '').strip(), p.get('mot_de_passe', '')
        telephone = normaliser_telephone(p.get('telephone', ''))
        district = p.get('district')
        erreurs = {c: 'Champ obligatoire.' for c, v in (('prenom', prenom), ('nom', nom), ('mot_de_passe', mdp)) if not v}
        if not p.get('telephone', '').strip():
            erreurs['telephone'] = 'Champ obligatoire.'
        elif not telephone:
            erreurs['telephone'] = 'Entrez au moins 9 chiffres, par exemple 820 000 011.'
        elif donnees.telephone_deja_pris(telephone):
            erreurs['telephone'] = 'Ce numéro a déjà un compte. Connectez-vous.'
        if district not in DISTRICTS:
            district = ''
        if mdp and 'mot_de_passe' not in erreurs:
            try:
                validate_password(mdp)
            except ValidationError as e:
                erreurs['mot_de_passe'] = ' '.join(e.messages)
        if not erreurs:
            utilisateur = Utilisateur.objects.create_user(telephone, mdp, prenom=prenom, nom=nom, role='proprietaire', district=district)
            login(request, utilisateur)
            messages.success(request, 'Compte créé. Bienvenue sur Wewa Pass.')
            journaliser(utilisateur, 'inscription_proprietaire', utilisateur)
            return redirect(ACCUEIL['proprietaire'])
    return render(request, 'public/inscription.html', {'erreurs': erreurs, 'saisie': request.POST, 'districts': DISTRICTS})


@require_POST
def deconnexion(request):
    logout(request)
    return redirect('accueil')


def demo(request, role):
    """Entrée en démonstration : ouvre le compte d'essai du rôle. Absent dès que MODE_DEMO est coupé."""
    if not settings.MODE_DEMO or role not in COMPTES_DEMO:
        raise Http404
    utilisateur = Utilisateur.objects.filter(telephone=COMPTES_DEMO[role]).first()
    if not utilisateur:
        messages.error(request, 'Les données de démonstration ne sont pas chargées : python manage.py charger_demo')
        return redirect('accueil')
    login(request, utilisateur, backend='django.contrib.auth.backends.ModelBackend')
    return redirect(ACCUEIL[role])


def verification(request, code):
    engin, etat = donnees.resoudre_code(code)
    if etat == 'ok':
        contexte = {'engin': donnees.fiche(engin)}
    else:
        contexte = {'engin': None, 'revoque': etat == 'revoque'}
    return render(request, 'public/verification.html', contexte, status=200 if etat == 'ok' else 404)


def manifeste(request):
    """Manifeste PWA : nom, couleurs et icône QR de l'application installée."""
    from django.http import JsonResponse
    from django.templatetags.static import static
    icones = [
        {'src': static('pwa/icone-192.png'), 'sizes': '192x192', 'type': 'image/png', 'purpose': 'any'},
        {'src': static('pwa/icone-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'any'},
        {'src': static('pwa/icone-maskable-512.png'), 'sizes': '512x512', 'type': 'image/png', 'purpose': 'maskable'},
    ]
    return JsonResponse({
        'name': 'Wewa Pass', 'short_name': 'Wewa Pass', 'lang': 'fr',
        'description': "Le dossier numérique des motos et tricycles de Kinshasa, avec un QR à scanner.",
        'id': '/', 'start_url': '/?source=pwa', 'scope': '/', 'display': 'standalone',
        'background_color': '#141517', 'theme_color': '#141517', 'icons': icones,
        'shortcuts': [{'name': 'Scanner un QR', 'url': '/agent/', 'icons': icones[:1]}],
    }, content_type='application/manifest+json')


def service_worker(request):
    """Servi à la racine (/sw.js) pour contrôler tout le site."""
    from django.template.loader import render_to_string
    from django.http import HttpResponse
    reponse = HttpResponse(render_to_string('pwa/sw.js'), content_type='application/javascript')
    reponse['Cache-Control'] = 'no-cache'
    reponse['Service-Worker-Allowed'] = '/'
    return reponse


def hors_ligne(request):
    return render(request, 'pwa/hors_ligne.html')


def changer_mot_de_passe(request):
    """Premier mot de passe personnel d'un compte créé par un propriétaire ou par le gestionnaire."""
    if not request.user.is_authenticated:
        return redirect('connexion')
    erreurs = {}
    if request.method == 'POST':
        nouveau, confirmation = request.POST.get('nouveau', ''), request.POST.get('confirmation', '')
        if not nouveau:
            erreurs['nouveau'] = 'Champ obligatoire.'
        elif nouveau != confirmation:
            erreurs['confirmation'] = 'Les deux mots de passe ne sont pas identiques.'
        else:
            try:
                validate_password(nouveau, request.user)
            except ValidationError as e:
                erreurs['nouveau'] = ' '.join(e.messages)
        if not erreurs:
            request.user.set_password(nouveau)
            request.user.doit_changer_mot_de_passe = False
            request.user.save()
            update_session_auth_hash(request, request.user)
            journaliser(request.user, 'mot_de_passe_change', request.user)
            messages.success(request, 'Mot de passe enregistré. Vous pouvez travailler.')
            return redirect(ACCUEIL[request.user.role])
    return render(request, 'public/mot_de_passe.html', {'erreurs': erreurs, 'obligatoire': request.user.doit_changer_mot_de_passe})
