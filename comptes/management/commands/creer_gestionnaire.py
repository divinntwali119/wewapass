"""Crée le premier compte gestionnaire à partir de variables d'environnement. Sans effet si elles manquent ou si le compte existe."""
import os

from django.core.management.base import BaseCommand

from comptes.models import Utilisateur, normaliser_telephone


class Command(BaseCommand):
    help = 'Crée un gestionnaire depuis ADMIN_TELEPHONE, ADMIN_MOT_DE_PASSE (et ADMIN_PRENOM, ADMIN_NOM).'

    def handle(self, *args, **options):
        telephone = normaliser_telephone(os.environ.get('ADMIN_TELEPHONE', ''))
        mot_de_passe = os.environ.get('ADMIN_MOT_DE_PASSE', '')
        if not telephone or not mot_de_passe:
            self.stdout.write('ADMIN_TELEPHONE ou ADMIN_MOT_DE_PASSE absent : aucun gestionnaire créé.')
            return
        if Utilisateur.objects.filter(telephone=telephone).exists():
            self.stdout.write('Le gestionnaire existe déjà : rien à faire.')
            return
        Utilisateur.objects.create_user(
            telephone, mot_de_passe, role='gestionnaire', is_staff=True,
            prenom=os.environ.get('ADMIN_PRENOM', 'Gestionnaire'), nom=os.environ.get('ADMIN_NOM', 'Wewa Pass'))
        self.stdout.write(self.style.SUCCESS('Gestionnaire créé.'))
