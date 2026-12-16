"""Données de démonstration : 3 propriétaires, 10 engins, des documents dans tous les états, des contrôles du jour."""
import random
from datetime import timedelta

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from certification import emission
from comptes.models import ProfilAgent, Utilisateur
from controles.lieux import POSTES
from controles.models import Controle, Signalement
from documents.models import Document, TypeDocument
from engins.models import Affectation, Engin
from interface import donnees

MOT_DE_PASSE = 'demo-wewa-2026'

PROPRIETAIRES = [('+243810000001', 'Mbuyi', 'Kalala', 'Espérance', 'Lukunga'),
                 ('+243810000002', 'Tshimanga', 'Ilunga', 'Patrick', 'Funa'),
                 ('+243810000003', 'Lukusa', 'Mwamba', 'Josée', 'Mont-Amba')]
CONDUCTEURS = [('+243820000011', 'Kabeya', 'Mutombo', 'Jonathan'), ('+243820000012', 'Nsimba', 'Kiala', 'Grâce'),
               ('+243820000013', 'Mpiana', 'Tshibangu', 'Dieudonné'), ('+243820000014', 'Kasongo', 'Banza', 'Fiston'),
               ('+243820000015', 'Ngoy', 'Mukendi', 'Rachel'), ('+243820000016', 'Bahati', 'Mulumba', 'Héritier'),
               ('+243820000017', 'Lumbu', 'Kanku', 'Sylvie')]

# plaque, type, marque, couleur, district, propriétaire, conducteur (index), cas
ENGINS = [
    ('1234 AB/01', 'moto', 'Haojue', 'Rouge', 'Lukunga', 0, 0, 'vert'),
    ('2087 CD/01', 'moto', 'Boxer', 'Noire', 'Lukunga', 0, 1, 'bientot'),
    ('3311 EF/01', 'tricycle', 'Bajaj', 'Jaune', 'Funa', 1, 2, 'expire'),
    ('4410 GH/01', 'moto', 'Yamaha', 'Bleue', 'Funa', 1, 3, 'vert'),
    ('5522 IJ/01', 'moto', 'TVS', 'Rouge', 'Mont-Amba', 2, 4, 'vert'),
    ('6603 KL/01', 'tricycle', 'Bajaj', 'Verte', 'Mont-Amba', 2, 5, 'sans'),
    ('7714 MN/01', 'moto', 'Honda', 'Noire', 'Tshangu', 0, 6, 'vole'),
    ('8825 OP/01', 'moto', 'Haojue', 'Grise', 'Tshangu', 1, None, 'attente'),
    ('9936 QR/01', 'moto', 'Boxer', 'Rouge', 'Lukunga', 2, None, 'vert'),
    ('1047 ST/01', 'tricycle', 'TVS', 'Blanche', 'Funa', 0, None, 'bientot'),
]
DOCS_ENGIN = ['vignette', 'assurance', 'controle', 'autorisation', 'numerotation', 'stationnement', 'fiche']


class Command(BaseCommand):
    help = 'Charge des données fictives de démonstration (sans valeur officielle).'

    def add_arguments(self, parser):
        parser.add_argument('--reinitialiser', action='store_true', help='Efface les engins, documents et contrôles avant de charger.')

    @transaction.atomic
    def handle(self, *args, **options):
        if Engin.objects.exists():
            if not options['reinitialiser']:
                raise CommandError('La base contient déjà des engins. Utilisez --reinitialiser pour repartir de zéro.')
            for modele in (Controle, Signalement, Document, Affectation, Engin):
                modele.objects.all().delete()
            Utilisateur.objects.filter(telephone__startswith='+2438').delete()
        rng = random.Random(7)
        jour = timezone.localdate()
        proprios = [self._compte(t, n, p, pr, 'proprietaire', d) for t, n, p, pr, d in PROPRIETAIRES]
        conducteurs = [self._compte(t, n, p, pr, 'conducteur', 'Lukunga') for t, n, p, pr in CONDUCTEURS]
        agent = self._compte('+243830000001', 'Ilunga', 'Kabongo', 'Sandrine', 'agent', 'Lukunga')
        ProfilAgent.objects.get_or_create(utilisateur=agent, defaults={'matricule': 'PCR-0412', 'service': 'pcr'})
        gestionnaire = self._compte('+243840000001', 'Bureau', '', 'des transports', 'gestionnaire', 'Lukunga')
        gestionnaire.prenom, gestionnaire.nom = 'Bureau des', 'transports'
        gestionnaire.save()

        engins = []
        for i, (plaque, type_, marque, couleur, district, p, c, cas) in enumerate(ENGINS):
            e = Engin.objects.create(type=type_, plaque=plaque, numero_chassis=f'LWB{type_[:2].upper()}{9000 + i:05d}KIN',
                                     marque=marque, couleur=couleur, district=district, proprietaire=proprios[p],
                                     est_vole=cas == 'vole', dossier='reconnu', reconnu_le=timezone.now())
            if c is not None:
                Utilisateur.objects.filter(id=conducteurs[c].id).update(cree_par=proprios[p])
                Affectation.objects.create(engin=e, conducteur=conducteurs[c], date_debut=jour - timedelta(days=200))
            emission.emettre(e)
            engins.append((e, c, cas))
            if cas != 'sans':
                self._documents(e, conducteurs[c] if c is not None else None, cas, jour)
        # Un signalement et des contrôles du jour sur les postes connus.
        Signalement.objects.create(auteur=conducteurs[0], engin=engins[0][0], type='abus',
                                   description='Contrôlé trois fois dans la matinée au même carrefour.')
        scannables = [e for e, _, _ in engins]
        for _ in range(26):
            e = rng.choice(scannables)
            _, _, lat, lon = rng.choice(POSTES)
            quand = timezone.now() - timedelta(minutes=rng.randint(1, 600))
            donnees.enregistrer_controle(e.certificat.jeton, round(lat + rng.uniform(-.0008, .0008), 6),
                                         round(lon + rng.uniform(-.0008, .0008), 6), 12, agent, quand)
        donnees.enregistrer_controle(scannables[1].certificat.jeton, None, None, None, agent)  # position illisible
        donnees.enregistrer_controle('faux-qr-demonstration', -4.32, 15.31, 20, agent)         # QR non reconnu
        self.stdout.write(self.style.SUCCESS(
            f'Démonstration chargée : {len(proprios)} propriétaires, {len(engins)} engins. '
            f'Mot de passe des comptes : {MOT_DE_PASSE}'))
        self.stdout.write('Comptes : propriétaire +243810000001, conducteur +243820000011, '
                          'agent +243830000001, gestionnaire +243840000001')

    def _compte(self, telephone, nom, postnom, prenom, role, district):
        u, cree = Utilisateur.objects.get_or_create(telephone=telephone, defaults={
            'nom': nom, 'postnom': postnom, 'prenom': prenom, 'role': role, 'district': district})
        if cree:
            u.set_password(MOT_DE_PASSE)
            u.save()
        return u

    def _documents(self, e, conducteur, cas, jour):
        valide = {'statut': 'valide', 'date_emission': jour - timedelta(days=150)}
        exp = jour + timedelta(days=200)
        for code in DOCS_ENGIN:
            if cas == 'expire' and code == 'controle':
                continue   # remplacé plus bas par une pièce rejetée
            expiration, statut = exp, 'valide'
            if cas == 'bientot' and code == 'assurance':
                expiration = jour + timedelta(days=9)
            if cas == 'expire' and code == 'vignette':
                expiration = jour - timedelta(days=12)
            if cas == 'attente' and code in ('vignette', 'assurance'):
                statut = 'soumis'
            Document.objects.create(type=TypeDocument.objects.get(code=code), engin=e, numero=f'{code[:3].upper()}-{e.id:04d}',
                                    date_emission=valide['date_emission'], date_expiration=expiration, statut=statut,
                                    valide_le=timezone.now() if statut == 'valide' else None)
        if conducteur:
            Document.objects.create(type=TypeDocument.objects.get(code='permis'), conducteur=conducteur,
                                    numero=f'PC-{conducteur.id:05d}', date_emission=jour - timedelta(days=300),
                                    date_expiration=jour + timedelta(days=500), statut='valide', valide_le=timezone.now())
        # Une pièce rejetée avec motif, pour montrer cet état au propriétaire.
        if cas == 'expire':
            Document.objects.create(type=TypeDocument.objects.get(code='controle'), engin=e, numero='CT-0003',
                                    date_emission=jour - timedelta(days=40), date_expiration=jour + timedelta(days=300),
                                    statut='rejete', motif_rejet='Photo illisible : redéposez un cliché net.')
