from django.core.management.base import BaseCommand

from certification import signature


class Command(BaseCommand):
    help = 'Crée une clé de signature pour les QR. À mettre dans la variable CLE_SIGNATURE, jamais dans le dépôt.'

    def handle(self, *args, **options):
        self.stdout.write(f'CLE_SIGNATURE={signature.nouvelle_cle()}')
        self.stderr.write('Gardez cette valeur secrète : qui la possède peut fabriquer de faux QR.')
