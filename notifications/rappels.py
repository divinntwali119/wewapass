"""Rappels d'expiration : 30, 7 et 1 jour avant l'échéance, un seul SMS par document et par seuil."""
from datetime import timedelta

from django.db import IntegrityError, transaction
from django.utils import timezone

from documents.models import Document

from .models import Rappel
from .sms import EnvoyeurConsole

SEUILS = (30, 7, 1)


def seuil_atteint(jours_restants):
    """Le seuil le plus serré franchi (1, 7 ou 30), ou None. Un document échu ne reçoit plus de rappel."""
    if jours_restants < 0:
        return None
    return next((s for s in sorted(SEUILS) if jours_restants <= s), None)


def destinataire_de(document):
    if document.conducteur_id:
        return document.conducteur
    return document.engin.proprietaire


def envoyer_rappels(envoyeur=None, aujourd_hui=None):
    """Renvoie le nombre de rappels envoyés. Relancer la commande le même jour n'envoie rien de plus."""
    envoyeur = envoyeur or EnvoyeurConsole()
    jour = aujourd_hui or timezone.localdate()
    envoyes = 0
    documents = Document.objects.filter(statut='valide', date_expiration__isnull=False,
                                        date_expiration__gte=jour,
                                        date_expiration__lte=jour + timedelta(days=max(SEUILS))
                                        ).select_related('type', 'engin__proprietaire', 'conducteur')
    for d in documents:
        seuil = seuil_atteint((d.date_expiration - jour).days)
        if seuil is None:
            continue
        cible = destinataire_de(d)
        try:
            with transaction.atomic():
                Rappel.objects.create(document=d, destinataire=cible, seuil_jours=seuil)
        except IntegrityError:
            continue
        sujet = d.engin.plaque if d.engin_id else 'votre permis'
        envoyeur.envoyer(cible.telephone, f'Wewa Pass : {d.type.libelle} ({sujet}) expire le '
                                          f'{d.date_expiration:%d/%m/%Y}. Renouvelez-le à temps.')
        envoyes += 1
    return envoyes
