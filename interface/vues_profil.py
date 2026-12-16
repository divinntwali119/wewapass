"""Profil de chaque personne connectée : sa photo, ses chiffres, et ce qui la concerne, en onglets."""
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import FileResponse, Http404
from django.shortcuts import redirect, render

from django.urls import reverse

from comptes.models import DISTRICTS, Utilisateur, journaliser
from comptes.permissions import ACCUEIL

from . import donnees
from .televersement import verifier_fichier

ROLES = {'proprietaire': 'Propriétaire', 'conducteur': 'Conducteur', 'agent': 'Agent de contrôle', 'gestionnaire': 'Gestionnaire'}


def _contenu(user):
    """(chiffres, onglets) selon le rôle. Chaque onglet : (code, libellé, éléments)."""
    if user.role == 'proprietaire':
        engins = donnees.liste_engins(proprietaire=user.id)
        cond = donnees.liste_conducteurs(user.id)
        return ([(len(engins), 'engin'), (len(cond), 'conducteur')],
                [('engins', 'Engins', engins), ('conducteurs', 'Conducteurs', cond), ('activite', 'Activité', None)])
    if user.role == 'conducteur':
        controles = donnees.liste_controles(conducteur_id=user.id, limite=30)
        engin = donnees.engin_du_conducteur(user.id)
        pieces = [p for p in donnees.pieces(engin) if p['type'].porte_sur == 'conducteur'] if engin else []
        return ([(len(controles), 'contrôle'), (1 if engin else 0, 'engin')],
                [('controles', 'Contrôles', controles), ('documents', 'Documents', pieces), ('activite', 'Activité', None)])
    if user.role == 'agent':
        scans = donnees.liste_controles(agent_id=user.id, limite=40)
        defauts = sum(c['statut'] in ('rouge', 'inconnu') for c in scans)
        return ([(len(scans), 'scan'), (defauts, 'en défaut')],
                [('scans', 'Scans', scans), ('activite', 'Activité', None)])
    agents = donnees.liste_agents()
    return ([(len(agents), 'agent'), (len(donnees.liste_engins()), 'engin')],
            [('agents', 'Agents', agents), ('journal', 'Journal', donnees.journal(30)), ('activite', 'Activité', None)])


@login_required
def profil(request):
    user = request.user
    chiffres, onglets = _contenu(user)
    actif = request.GET.get('onglet') or onglets[0][0]
    if actif not in {o[0] for o in onglets}:
        actif = onglets[0][0]
    elements = next(o[2] for o in onglets if o[0] == actif)
    if actif == 'activite':
        elements = donnees.notifications(user, limite=20)
    pluriels = {'engin': 'engins', 'conducteur': 'conducteurs', 'contrôle': 'contrôles', 'scan': 'scans', 'agent': 'agents', 'en défaut': 'en défaut'}
    stats = [{'n': n, 'libelle': mot if n < 2 else pluriels[mot]} for n, mot in chiffres]
    depuis = user.date_creation.strftime('%m/%Y')
    bio = {
        'proprietaire': f'Propriétaire d’engins à Kinshasa{(", district " + user.district) if user.district else ""}. Membre depuis {depuis}.',
        'conducteur': f'Conducteur{(", district " + user.district) if user.district else ""}. Membre depuis {depuis}.',
        'agent': f'Agent de contrôle{(", district " + user.district) if user.district else ""}. Votre position n’est enregistrée qu’à chaque scan.',
        'gestionnaire': 'Gestionnaire : vous voyez tous les engins, les agents et les contrôles.',
    }[user.role]
    return render(request, 'profil/profil.html', {
        'p': user, 'role_libelle': ROLES[user.role], 'stats': stats, 'onglets': [(c, l) for c, l, _ in onglets],
        'actif': actif, 'elements': elements, 'bio': bio, 'retour': reverse(ACCUEIL[user.role]),
    })


@login_required
def modifier(request):
    user = request.user
    erreurs = {}
    if request.method == 'POST':
        p = request.POST
        prenom, nom, postnom = p.get('prenom', '').strip(), p.get('nom', '').strip(), p.get('postnom', '').strip()
        district = p.get('district', '')
        if not prenom:
            erreurs['prenom'] = 'Champ obligatoire.'
        if not nom:
            erreurs['nom'] = 'Champ obligatoire.'
        if district and district not in DISTRICTS:
            erreurs['district'] = 'Choisissez un district.'
        photo = request.FILES.get('photo')
        if photo:
            erreur = verifier_fichier(photo)
            if not erreur and photo.name.lower().endswith('.pdf'):
                erreur = 'Choisissez une image JPG ou PNG.'
            if erreur:
                erreurs['photo'] = erreur
        if not erreurs:
            user.prenom, user.nom, user.postnom, user.district = prenom, nom, postnom, district
            if photo:
                user.photo = photo
            elif p.get('retirer_photo') and user.photo:
                user.photo.delete(save=False)
                user.photo = ''
            user.save()
            journaliser(user, 'profil_modifie', user)
            messages.success(request, 'Profil enregistré.')
            return redirect('profil')
    return render(request, 'profil/modifier.html', {'p': user, 'erreurs': erreurs, 'saisie': request.POST, 'districts': DISTRICTS})


@login_required
def photo(request, pk):
    """La photo d'une personne, rendue seulement à elle-même, au gestionnaire, aux agents et au propriétaire qui a créé le compte."""
    cible = Utilisateur.objects.filter(pk=pk).exclude(photo='').first()
    u = request.user
    if not cible or not (u.id == cible.id or u.role in ('gestionnaire', 'agent') or cible.cree_par_id == u.id):
        raise Http404
    reponse = FileResponse(cible.photo.open('rb'))
    reponse['X-Content-Type-Options'] = 'nosniff'
    reponse['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; sandbox"
    reponse['Cache-Control'] = 'private, max-age=300'
    return reponse
