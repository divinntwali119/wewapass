"""Supprime les données fictives de démonstration, et seulement elles : les vrais comptes et leurs engins restent."""
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from certification.models import Certificat
from comptes.management.commands import charger_demo as demo
from comptes.models import JournalAudit, Utilisateur
from controles.models import Controle, Signalement
from documents.models import Document
from engins.models import Affectation, Engin
from notifications.models import Rappel


def telephones_demo():
    return ({t for t, *_ in demo.PROPRIETAIRES} | {t for t, *_ in demo.CONDUCTEURS}
            | {'+243830000001', '+243840000001'})


class Command(BaseCommand):
    help = 'Supprime les comptes, engins, documents et contrôles fictifs de la démonstration. Garde les types de documents.'

    def add_arguments(self, parser):
        parser.add_argument('--oui', action='store_true', help='Confirme la suppression.')

    @transaction.atomic
    def handle(self, *args, **options):
        if not options['oui']:
            raise CommandError('Ajoutez --oui pour confirmer la suppression des données de démonstration.')
        comptes = Utilisateur.objects.filter(telephone__in=telephones_demo())
        engins = Engin.objects.filter(proprietaire__in=comptes)
        # Les engins des comptes de démonstration, avec tout ce qui s'y rattache (documents, QR, affectations, contrôles).
        Controle.objects.filter(engin__in=engins).delete()
        Controle.objects.filter(agent__in=comptes).delete()
        Controle.objects.filter(engin__isnull=True, agent__isnull=True).delete()
        Signalement.objects.filter(auteur__in=comptes).delete()
        Rappel.objects.filter(destinataire__in=comptes).delete()
        Document.objects.filter(engin__in=engins).delete()
        Document.objects.filter(conducteur__in=comptes).delete()
        Certificat.objects.filter(engin__in=engins).delete()
        Affectation.objects.filter(engin__in=engins).delete()
        Affectation.objects.filter(conducteur__in=comptes).delete()
        n_engins = engins.count()
        engins.delete()
        JournalAudit.objects.filter(acteur__in=comptes).delete()
        n_comptes = comptes.count()
        comptes.delete()
        self.stdout.write(self.style.SUCCESS(f'Démonstration supprimée : {n_comptes} comptes, {n_engins} engins.'))
