"""Émission, révocation et vérification des certificats QR."""
from django.db import transaction
from django.utils import timezone

from comptes.models import journaliser

from . import signature
from .models import Certificat


def emettre(engin, acteur=None):
    """Le certificat de l'engin, créé au besoin. Ne change rien s'il existe déjà."""
    with transaction.atomic():
        certificat = Certificat.objects.filter(engin=engin).first()
        if certificat:
            return certificat
        maintenant = timezone.now()
        certificat = Certificat.objects.create(engin=engin, version=1, emis_le=maintenant,
                                               jeton=signature.signer(engin.id, 1, maintenant))
        journaliser(acteur, 'emission_certificat', engin, version=1)
        return certificat


def revoquer_et_reemettre(engin, acteur=None):
    """L'ancien QR devient « certificat révoqué » : sa version n'est plus la bonne."""
    with transaction.atomic():
        certificat = Certificat.objects.select_for_update().get(engin=engin)
        certificat.version += 1
        certificat.emis_le = timezone.now()
        certificat.jeton = signature.signer(engin.id, certificat.version, certificat.emis_le)
        certificat.save()
        journaliser(acteur, 'emission_certificat', engin, version=certificat.version, revocation=True)
        return certificat


def verifier(jeton):
    """(certificat, etat) avec etat 'ok', 'revoque' ou 'inconnu'. Un faux QR ne touche pas la base."""
    contenu = signature.lire(jeton or '')
    if not contenu:
        return None, 'inconnu'
    certificat = Certificat.objects.select_related('engin').filter(engin_id=contenu['e']).first()
    if not certificat:
        return None, 'inconnu'
    return certificat, 'ok' if certificat.version == contenu['v'] else 'revoque'
