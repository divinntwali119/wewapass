from django.db import models
from django.utils import timezone


class Rappel(models.Model):
    """Un rappel d'expiration par document et par seuil : la contrainte empêche tout double envoi."""
    document = models.ForeignKey('documents.Document', on_delete=models.CASCADE, related_name='rappels')
    destinataire = models.ForeignKey('comptes.Utilisateur', on_delete=models.CASCADE, related_name='rappels')
    seuil_jours = models.PositiveSmallIntegerField()
    canal = models.CharField(max_length=8, choices=[('sms', 'SMS'), ('interne', 'Interne')], default='sms')
    envoye_le = models.DateTimeField(default=timezone.now)

    class Meta:
        constraints = [models.UniqueConstraint(fields=['document', 'destinataire', 'seuil_jours'], name='un_rappel_par_seuil')]
