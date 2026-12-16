"""Espace gestionnaire : validation, reconnaissance des engins, agents, tableau de bord, carte des scans, journal."""
from datetime import timedelta

from django.contrib import messages
from django.http import Http404, JsonResponse
from django.shortcuts import redirect, render
from django.utils import timezone

from comptes.models import journaliser
from comptes.permissions import role_requis

from . import donnees

STATUTS = ('vert', 'orange', 'rouge')
MAX_POINTS = 2000
gestionnaire = role_requis('gestionnaire')


@gestionnaire
def tableau(request):
    engins = donnees.liste_engins()
    total = len(engins) or 1
    par_statut = [{'statut': s, 'n': sum(e['statut'] == s for e in engins)} for s in STATUTS]
    for ligne in par_statut:
        ligne['part'] = round(100 * ligne['n'] / total)
    par_district = []
    for district in donnees.DISTRICTS:
        ici = [e for e in engins if e['district'] == district]
        n = len(ici) or 1
        ligne = {'nom': district, 'total': len(ici)}
        for s in STATUTS:
            ligne[s] = sum(e['statut'] == s for e in ici)
            ligne[f'part_{s}'] = round(100 * ligne[s] / n)
        par_district.append(ligne)

    # Activité : les 7 derniers jours en une requête ; aujourd'hui et les 12 dernières heures s'en déduisent.
    semaine = donnees.controles_filtres({'periode': '7j'})
    maintenant = timezone.localtime()
    du_jour = [c for c in semaine if timezone.localtime(c['quand']).date() == maintenant.date()]
    debut = maintenant.replace(minute=0, second=0, microsecond=0) - timedelta(hours=11)
    heures = []
    for i in range(12):
        h = debut + timedelta(hours=i)
        n = sum(1 for c in semaine if h <= timezone.localtime(c['quand']) < h + timedelta(hours=1))
        heures.append({'h': h.strftime('%Hh'), 'n': n})
    plus_haut = max((x['n'] for x in heures), default=0) or 1
    for x in heures:
        x['pct'] = max(round(100 * x['n'] / plus_haut), 4 if x['n'] else 0)
    jour = {s: sum(c['statut'] == s for c in du_jour) for s in (*STATUTS, 'inconnu')}
    jour['total'] = len(du_jour)
    agents = {}
    for c in du_jour:
        if c['agent']:
            a = agents.setdefault(c['agent'], {'nom': c['agent'], 'n': 0, 'defauts': 0})
            a['n'] += 1
            a['defauts'] += c['statut'] in ('rouge', 'inconnu')
    attente = donnees.a_valider()
    a_reconnaitre = sum(e['dossier'] == 'en_attente' for e in engins)
    a_traiter = [
        {'n': len(attente), 'libelle': 'Documents à valider', 'url': 'file_validation'},
        {'n': a_reconnaitre, 'libelle': 'Engins à examiner', 'url': 'engins', 'requete': '?dossier=en_attente'},
        {'n': sum(not s['traite'] for s in donnees.liste_signalements()), 'libelle': 'Signalements ouverts', 'url': 'signalements'},
    ]
    return render(request, 'gestionnaire/tableau.html', {
        'total': len(engins), 'par_statut': par_statut, 'par_district': par_district, 'a_traiter': a_traiter,
        'jour': jour, 'heures': heures, 'agents_jour': sorted(agents.values(), key=lambda a: -a['n'])[:5],
        'controles': du_jour[:7], 'nb_controles': len(du_jour), 'aujourdhui': maintenant,
        # Une alerte par engin volé : son scan le plus récent.
        'alertes': list({c['engin']: c for c in reversed(du_jour) if c['vole']}.values()),
    })


@gestionnaire
def file_validation(request):
    return render(request, 'gestionnaire/validation.html', {'documents': donnees.a_valider()})


@gestionnaire
def fiche_document(request, pk):
    doc = donnees.document(pk)
    if not doc:
        raise Http404('Document introuvable')
    erreur = ''
    if request.method == 'POST' and doc['statut'] == 'soumis':
        decision, motif = request.POST.get('decision'), request.POST.get('motif', '').strip()
        if decision == 'valider':
            donnees.decider(pk, True, acteur=request.user)
            messages.success(request, 'Document validé.')
            return redirect('file_validation')
        if decision == 'rejeter' and motif:
            donnees.decider(pk, False, motif, acteur=request.user)
            messages.success(request, 'Document rejeté.')
            return redirect('file_validation')
        erreur = 'Écrivez le motif du rejet.'
    nom = doc['nom_fichier'].lower()
    return render(request, 'gestionnaire/document.html', {
        'doc': doc, 'erreur': erreur, 'apercu_image': nom.endswith(('.jpg', '.jpeg', '.png')), 'apercu_pdf': nom.endswith('.pdf')})


@gestionnaire
def engins(request):
    liste = donnees.liste_engins()
    statut, district, texte, dossier = (request.GET.get(k, '').strip() for k in ('statut', 'district', 'q', 'dossier'))
    if dossier:
        liste = [e for e in liste if e['dossier'] == dossier]
    if statut:
        liste = [e for e in liste if e['statut'] == statut]
    if district:
        liste = [e for e in liste if e['district'] == district]
    if texte:
        liste = [e for e in liste
                 if texte.lower() in f'{e["plaque"]} {(e["conducteur_info"] or {}).get("prenom", "")} {(e["conducteur_info"] or {}).get("nom", "")}'.lower()]
    return render(request, 'gestionnaire/engins.html', {'engins': liste, 'districts': donnees.DISTRICTS, 'filtre': request.GET})


@gestionnaire
def engin(request, pk):
    brut = donnees.engin_brut(pk)
    if not brut:
        raise Http404('Engin introuvable')
    if request.method == 'POST':
        motif = request.POST.get('motif', '').strip()
        decision = request.POST.get('dossier')
        if decision == 'reconnaitre':
            ok, erreur = donnees.reconnaitre(pk, request.user)
            (messages.success if ok else messages.error)(request, 'Engin reconnu : son QR est émis, le propriétaire peut ajouter son conducteur.' if ok else erreur)
        elif decision == 'refuser':
            if motif:
                donnees.refuser(pk, motif, request.user)
                messages.success(request, 'Dossier refusé. Le propriétaire voit le motif.')
            else:
                messages.error(request, 'Écrivez le motif du refus.')
        elif request.POST.get('lever'):
            donnees.suspendre(pk, '', request.user)
            messages.success(request, 'Suspension levée.')
        elif motif:
            donnees.suspendre(pk, motif, request.user)
            messages.success(request, 'Engin suspendu.')
        else:
            messages.error(request, 'Écrivez le motif de la suspension.')
        return redirect('engin_supervision', pk)
    return render(request, 'gestionnaire/engin.html', {
        'engin': donnees.fiche(brut), 'pieces': donnees.pieces(brut), 'controles': donnees.liste_controles(engin_id=pk, limite=10),
        'manquants': donnees.documents_engin_manquants(pk)})


@gestionnaire
def signalements(request):
    if request.method == 'POST':
        if (request.POST.get('id') or '').isdigit():
            donnees.traiter_signalement(int(request.POST['id']))
        return redirect('signalements')
    return render(request, 'gestionnaire/signalements.html', {'signalements': donnees.liste_signalements()})


@gestionnaire
def carte(request):
    # La carte montre des positions d'agents : chaque ouverture est inscrite au journal d'audit.
    journaliser(request.user, 'ouverture_carte')
    return render(request, 'gestionnaire/carte.html', {'districts': donnees.DISTRICTS, 'agents': donnees.nom_agents()})


@gestionnaire
def api_scans(request):
    """Scans en GeoJSON. `depuis` : dernier identifiant déjà reçu."""
    if request.GET.get('simuler') == '1':
        donnees.simuler_scan(request.user)
    depuis = request.GET.get('depuis', '0')
    depuis = int(depuis) if depuis.isdigit() else 0
    tous = donnees.controles_filtres(request.GET)
    compteurs = {s: sum(c['statut'] == s for c in tous) for s in (*STATUTS, 'inconnu')}
    compteurs.update(total=len(tous), sans_position=sum(c['lat'] is None for c in tous))
    nouveaux = sorted((c for c in tous if c['id'] > depuis), key=lambda c: c['id'])[-MAX_POINTS:]
    traits = [{
        'type': 'Feature',
        'geometry': None if c['lat'] is None else {'type': 'Point', 'coordinates': [c['lon'], c['lat']]},
        'properties': {
            **{k: c[k] for k in ('id', 'plaque', 'statut', 'motifs', 'agent', 'district', 'lieu', 'conducteur_nom', 'vole', 'engin')},
            'heure': timezone.localtime(c['quand']).strftime('%H:%M'),
        },
    } for c in nouveaux]
    return JsonResponse({'type': 'FeatureCollection', 'features': traits, 'compteurs': compteurs,
                         'postes': [{'nom': n, 'district': d, 'lat': la, 'lon': lo} for n, d, la, lo in donnees.POSTES],
                         'dernier': max(depuis, donnees.dernier_controle_id())})


@gestionnaire
def agents(request):
    """Les agents de contrôle : leur activité, et leurs accès (réinitialiser, couper, rétablir)."""
    if request.method == 'POST':
        erreur = donnees.agir_sur_agent(request.user, request.POST.get('id') or 0, request.POST.get('action', ''),
                                        request.POST.get('mot_de_passe', ''))
        messages.error(request, erreur) if erreur else messages.success(request, 'Fait.')
        return redirect('agents')
    return render(request, 'gestionnaire/agents.html', {'agents': donnees.liste_agents()})


@gestionnaire
def nouvel_agent(request):
    erreurs = {}
    if request.method == 'POST':
        p = request.POST
        champs = {c: p.get(c, '').strip() for c in ('prenom', 'nom', 'telephone', 'matricule', 'service', 'district')}
        champs['mot_de_passe'] = p.get('mot_de_passe', '')
        agent, erreurs = donnees.creer_agent(champs, request.user)
        if agent:
            messages.success(request, f'Compte créé pour {agent.nom_complet}. Remettez-lui son numéro et ce mot de passe : '
                                      'il choisira le sien à sa première connexion.')
            return redirect('agents')
    return render(request, 'gestionnaire/nouvel_agent.html', {
        'erreurs': erreurs, 'saisie': request.POST, 'services': donnees.SERVICES, 'districts': donnees.DISTRICTS})


@gestionnaire
def journal(request):
    return render(request, 'gestionnaire/journal.html', {'lignes': donnees.journal()})
