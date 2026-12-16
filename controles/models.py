from django.conf import settings
from django.db import models
from django.utils import timezone


class Controle(models.Model):
    STATUTS = [('vert', 'En règle'), ('orange', 'Expire bientôt'), ('rouge', 'Pas en règle'), ('inconnu', 'QR non reconnu')]
    engin = models.ForeignKey('engins.Engin', null=True, blank=True, on_delete=models.SET_NULL, related_name='controles')
    agent = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, on_delete=models.SET_NULL, related_name='controles_faits')
    conducteur_present = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL,
                                           related_name='controles_subis')
    scanne_le = models.DateTimeField(default=timezone.now)
    recu_le = models.DateTimeField(default=timezone.now)
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    precision_m = models.FloatField(null=True, blank=True)
    district = models.CharField(max_length=12, blank=True)
    lieu = models.CharField(max_length=80, blank=True)
    statut_constate = models.CharField(max_length=8, choices=STATUTS)
    motifs = models.JSONField(default=list)
    est_vole = models.BooleanField(default=False)
    hors_ligne = models.BooleanField(default=False)

    class Meta:
        ordering = ['-scanne_le']
        indexes = [models.Index(fields=['scanne_le']), models.Index(fields=['statut_constate', 'scanne_le'])]


class Signalement(models.Model):
    TYPES = [('abus', 'Contrôle abusif'), ('vol', 'Vol'), ('autre', 'Autre')]
    auteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='signalements')
    engin = models.ForeignKey('engins.Engin', null=True, blank=True, on_delete=models.SET_NULL, related_name='signalements')
    controle = models.ForeignKey(Controle, null=True, blank=True, on_delete=models.SET_NULL, related_name='signalements')
    type = models.CharField(max_length=6, choices=TYPES)
    description = models.TextField()
    cree_le = models.DateTimeField(default=timezone.now)
    traite = models.BooleanField(default=False)

    class Meta:
        ordering = ['-cree_le']
