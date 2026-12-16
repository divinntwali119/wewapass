from django.core.management.base import BaseCommand

from notifications.rappels import envoyer_rappels
from notifications.sms import EnvoyeurConsole


class Command(BaseCommand):
    help = 'Envoie les rappels d’expiration (30, 7 et 1 jour). À lancer chaque jour.'

    def handle(self, *args, **options):
        n = envoyer_rappels(EnvoyeurConsole(sortie=self.stdout))
        self.stdout.write(self.style.SUCCESS(f'{n} rappel(s) envoyé(s).'))
