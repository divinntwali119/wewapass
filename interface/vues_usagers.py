"""Espaces propriétaire et conducteur : chacun ne voit que ce qui lui appartient."""
from datetime import date

from django.contrib import messages
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from comptes.permissions import role_requis

from . import donnees
from .televersement import verifier_fichier

proprietaire = role_requis('proprietaire')
conducteur = role_requis('conducteur')


def _mon_engin(request, pk):
    """Un propriétaire ne voit que ses engins."""
    engin = donnees.engin_brut(pk, proprietaire=request.user.id)
    if not engin:
        raise Http404('Engin introuvable')
    return engin


@proprietaire
def mes_engins(request):
    engins = donnees.liste_engins(proprietaire=request.user.id)
    comptes = {s: sum(e['statut'] == s for e in engins) for s in ('vert', 'orange', 'rouge')}
    return render(request, 'proprietaire/liste.html', {'engins': engins, 'comptes': comptes})


@proprietaire
def ajouter_engin(request):
    erreurs = {}
    if request.method == 'POST':
        champs = ['type', 'plaque', 'chassis', 'marque', 'couleur', 'district']
        saisie = {c: request.POST.get(c, '').strip() for c in champs}
        erreurs = {c: 'Champ obligatoire.' for c in champs if not saisie[c]}
        if saisie['chassis'] and donnees.chassis_existe(saisie['chassis']):
            erreurs['chassis'] = 'Ce numéro de châssis est déjà enregistré.'
        if saisie['type'] not in ('moto', 'tricycle'):
            erreurs['type'] = 'Choisissez moto ou tricycle.'
        if saisie['district'] not in donnees.DISTRICTS:
            erreurs['district'] = 'Choisissez un district.'
        if not erreurs:
            engin = donnees.ajouter_engin(saisie, request.user.id, request.user)
            messages.success(request, 'Engin ajouté. Déposez ses documents : le gestionnaire les examinera, puis reconnaîtra votre engin.')
            return redirect('engin', engin['id'])
    return render(request, 'proprietaire/ajouter.html',
                  {'erreurs': erreurs, 'saisie': request.POST, 'districts': donnees.DISTRICTS})


@proprietaire
def engin(request, pk):
    brut = _mon_engin(request, pk)
    f = donnees.fiche(brut)
    return render(request, 'proprietaire/engin.html', {
        'engin': f, 'pieces': donnees.pieces(brut), 'controles': donnees.liste_controles(engin_id=pk, limite=5),
        'url_qr': request.build_absolute_uri(reverse('verification', args=[f['code']])) if f['code'] else '',
        'erreurs_conducteur': {}, 'saisie_conducteur': {},
    })


@proprietaire
@require_POST
def ajouter_conducteur(request, pk):
    """Le propriétaire crée le compte de son conducteur (téléphone + mot de passe provisoire) et l'affecte."""
    brut = _mon_engin(request, pk)
    p = request.POST
    personne, erreurs = donnees.creer_conducteur(pk, p.get('prenom', '').strip(), p.get('nom', '').strip(),
                                                 p.get('telephone', ''), p.get('mot_de_passe', ''), request.user)
    if personne:
        messages.success(request, f'Compte créé pour {personne["prenom"]} {personne["nom"]}. Donnez-lui son numéro et ce mot de passe : '
                                  'il choisira le sien à sa première connexion.')
        return redirect('engin', pk)
    f = donnees.fiche(brut)
    return render(request, 'proprietaire/engin.html', {
        'engin': f, 'pieces': donnees.pieces(brut), 'controles': donnees.liste_controles(engin_id=pk, limite=5),
        'url_qr': request.build_absolute_uri(reverse('verification', args=[f['code']])) if f['code'] else '',
        'erreurs_conducteur': erreurs, 'saisie_conducteur': p,
    })


@proprietaire
def conducteurs(request):
    """Les conducteurs créés par ce propriétaire : réinitialiser leur mot de passe, désactiver ou réactiver leur accès."""
    if request.method == 'POST':
        erreur = donnees.agir_sur_compte(request.user, request.POST.get('id') or 0, 'conducteur',
                                         request.POST.get('action', ''), request.POST.get('mot_de_passe', ''))
        if erreur:
            messages.error(request, erreur)
        else:
            messages.success(request, 'Fait.')
        return redirect('conducteurs')
    return render(request, 'proprietaire/conducteurs.html', {'conducteurs': donnees.liste_conducteurs(request.user.id)})


@proprietaire
@require_POST
def changer_conducteur(request, pk):
    _mon_engin(request, pk)
    personne, erreur = donnees.affecter(pk, request.POST.get('telephone', ''), request.user)
    if personne:
        messages.success(request, f'{personne["prenom"]} {personne["nom"]} conduit maintenant cet engin.')
    else:
        messages.error(request, erreur)
    return redirect('engin', pk)


@proprietaire
@require_POST
def vol(request, pk):
    _mon_engin(request, pk)
    vole = request.POST.get('vole') == '1'
    donnees.declarer_vol(pk, vole, request.user)
    messages.success(request, 'Engin déclaré volé : il passe en rouge à tout scan.' if vole else 'Déclaration de vol retirée.')
    return redirect('engin', pk)


def _date(texte):
    try:
        return date.fromisoformat(texte)
    except ValueError:
        return None


def _valider_depot(post, fichiers, types_permis):
    """(champs, erreurs) d'un formulaire de dépôt de document."""
    erreurs = {}
    type_ = post.get('type', '')
    numero = post.get('numero', '').strip()
    emission, expiration = _date(post.get('emission', '')), _date(post.get('expiration', ''))
    fichier = fichiers.get('fichier')
    if type_ not in types_permis:
        erreurs['type'] = 'Choisissez le document.'
    if not numero:
        erreurs['numero'] = 'Champ obligatoire.'
    if not emission:
        erreurs['emission'] = 'Indiquez la date d’émission.'
    if not expiration:
        erreurs['expiration'] = 'Indiquez la date d’expiration.'
    elif emission and expiration <= emission:
        erreurs['expiration'] = 'L’expiration doit suivre l’émission.'
    erreur_fichier = verifier_fichier(fichier)
    if erreur_fichier:
        erreurs['fichier'] = erreur_fichier
    return {'type': type_, 'numero': numero, 'emission': emission, 'expiration': expiration, 'fichier': fichier}, erreurs


@proprietaire
def deposer_document(request, pk):
    brut = _mon_engin(request, pk)
    erreurs = {}
    types = donnees.types_a_deposer()
    if request.method == 'POST':
        permis = {t.code: t for t in types}
        champs, erreurs = _valider_depot(request.POST, request.FILES, permis)
        if not erreurs and permis[champs['type']].porte_sur == 'conducteur' and not brut['conducteur']:
            erreurs['type'] = 'Affectez d’abord un conducteur.'
        if not erreurs:
            donnees.deposer(champs['type'], pk, champs['numero'], champs['emission'], champs['expiration'],
                            brut['conducteur'], champs['fichier'], request.user)
            messages.success(request, 'Document envoyé. Il attend la validation du gestionnaire.')
            return redirect('engin', pk)
    return render(request, 'proprietaire/document.html', {
        'engin': donnees.fiche(brut), 'types': types, 'erreurs': erreurs, 'saisie': request.POST or request.GET,
    })


@proprietaire
def carte_qr(request, pk):
    f = donnees.fiche(_mon_engin(request, pk))
    if not f['code']:
        messages.error(request, 'Le QR sera disponible quand le gestionnaire aura reconnu votre engin.')
        return redirect('engin', pk)
    url = request.build_absolute_uri(reverse('verification', args=[f['code']]))
    return render(request, 'proprietaire/carte_qr.html', {'engin': f, 'url_qr': url})


@conducteur
def mon_statut(request):
    engin = donnees.engin_du_conducteur(request.user.id)
    a_faire = [p for p in donnees.pieces(engin) if p['niveau'] != 'vert'] if engin else []
    return render(request, 'conducteur/statut.html', {
        'engin': engin, 'a_faire': a_faire, 'conducteur': donnees.personne(request.user),
        'url_qr': request.build_absolute_uri(reverse('verification', args=[engin['code']])) if engin and engin['code'] else '',
    })


@conducteur
def mes_controles(request):
    return render(request, 'conducteur/controles.html', {'controles': donnees.liste_controles(conducteur_id=request.user.id)})


@conducteur
def deposer_permis(request):
    """Le conducteur dépose lui-même son permis."""
    erreurs = {}
    types = [t for t in donnees.types_a_deposer() if t.porte_sur == 'conducteur']
    if request.method == 'POST':
        permis = {t.code: t for t in types}
        champs, erreurs = _valider_depot(request.POST, request.FILES, permis)
        if not erreurs:
            donnees.deposer(champs['type'], None, champs['numero'], champs['emission'], champs['expiration'],
                            request.user.id, champs['fichier'], request.user)
            messages.success(request, 'Permis envoyé. Il attend la validation du gestionnaire.')
            return redirect('mon_statut')
    return render(request, 'conducteur/permis.html', {'types': types, 'erreurs': erreurs, 'saisie': request.POST})


@conducteur
def signaler(request):
    engin = donnees.engin_du_conducteur(request.user.id)
    erreurs = {}
    types = [('abus', 'Contrôle abusif'), ('vol', 'Vol'), ('autre', 'Autre')]
    if request.method == 'POST':
        type_, description = request.POST.get('type', ''), request.POST.get('description', '').strip()
        if type_ not in dict(types):
            erreurs['type'] = 'Choisissez un motif.'
        if not description:
            erreurs['description'] = 'Racontez ce qui s’est passé.'
        if not erreurs:
            donnees.signaler(request.user.id, engin['id'] if engin else None, type_, description)
            messages.success(request, 'Signalement envoyé au gestionnaire.')
            return redirect('mes_controles')
    return render(request, 'conducteur/signaler.html', {'erreurs': erreurs, 'saisie': request.POST, 'types': types})


def fichier_document(request, pk):
    """Le fichier d'un document, rendu seulement à son propriétaire, au conducteur concerné et au gestionnaire."""
    if not request.user.is_authenticated:
        raise Http404
    d = donnees.document_modele(pk)
    if not d or not d.fichier:
        raise Http404
    u = request.user
    autorise = (u.role == 'gestionnaire' or d.conducteur_id == u.id
                or (d.engin_id and d.engin.proprietaire_id == u.id))
    if not autorise:
        raise Http404
    reponse = FileResponse(d.fichier.open('rb'))
    reponse['X-Content-Type-Options'] = 'nosniff'
    if not d.fichier.name.lower().endswith('.pdf'):
        reponse['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; sandbox"
    return reponse
