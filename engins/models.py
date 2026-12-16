from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone

from comptes.models import DISTRICTS


class Engin(models.Model):
    TYPES = [('moto', 'Moto'), ('tricycle', 'Tricycle')]
    type = models.CharField(max_length=8, choices=TYPES)
    plaque = models.CharField(max_length=20)
    numero_chassis = models.CharField('numéro de châssis', max_length=40, unique=True)
    marque = models.CharField(max_length=60)
    couleur = models.CharField(max_length=30)
    district = models.CharField(max_length=12, choices=[(d, d) for d in DISTRICTS])
    proprietaire = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name='engins')
    est_vole = models.BooleanField('déclaré volé', default=False)
    suspendu = models.BooleanField(default=False)
    motif_suspension = models.CharField(max_length=200, blank=True)
    # Le propriétaire dépose les documents, le gestionnaire les examine puis reconnaît l'engin : seul un engin reconnu a un QR.
    DOSSIERS = [('en_attente', 'Dossier en examen'), ('reconnu', 'Reconnu'), ('refuse', 'Dossier refusé')]
    dossier = models.CharField(max_length=10, choices=DOSSIERS, default='en_attente')
    reconnu_le = models.DateTimeField(null=True, blank=True)
    reconnu_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    motif_refus = models.CharField(max_length=200, blank=True)
    date_creation = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['id']

    def __str__(self):
        return f'{self.plaque} ({self.get_type_display()})'


class Affectation(models.Model):
    """Le conducteur d'un engin. Une seule affectation en cours (date_fin vide) par engin et par conducteur."""
    engin = models.ForeignKey(Engin, on_delete=models.CASCADE, related_name='affectations')
    conducteur = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='affectations')
    date_debut = models.DateField()
    date_fin = models.DateField(null=True, blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(fields=['engin'], condition=Q(date_fin__isnull=True), name='une_affectation_en_cours_par_engin'),
            models.UniqueConstraint(fields=['conducteur'], condition=Q(date_fin__isnull=True), name='un_engin_en_cours_par_conducteur'),
        ]

    def __str__(self):
        return f'{self.conducteur} sur {self.engin}'
