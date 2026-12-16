from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class TypeDocument(models.Model):
    PORTE_SUR = [('engin', 'Engin'), ('conducteur', 'Conducteur')]
    code = models.SlugField(unique=True)
    libelle = models.CharField(max_length=80)
    feminin = models.BooleanField(default=False, help_text='Pour accorder « expirée » / « expiré ».')
    porte_sur = models.CharField(max_length=10, choices=PORTE_SUR)
    s_applique_a = models.CharField(max_length=8, choices=[('moto', 'Moto'), ('tricycle', 'Tricycle'), ('les_deux', 'Les deux')],
                                    default='les_deux')
    obligatoire = models.BooleanField(default=True)
    duree_validite_mois = models.PositiveSmallIntegerField(null=True, blank=True)
    actif = models.BooleanField(default=True)
    ordre = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['ordre', 'id']

    def __str__(self):
        return self.libelle


def chemin_fichier(document, nom):
    return f'documents/{document.type.code}/{timezone.now():%Y%m}/{nom}'


class Document(models.Model):
    STATUTS = [('soumis', 'Soumis'), ('valide', 'Validé'), ('rejete', 'Rejeté')]
    type = models.ForeignKey(TypeDocument, on_delete=models.PROTECT, related_name='documents')
    engin = models.ForeignKey('engins.Engin', null=True, blank=True, on_delete=models.CASCADE, related_name='documents')
    conducteur = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.CASCADE,
                                   related_name='documents')
    numero = models.CharField(max_length=60)
    date_emission = models.DateField()
    date_expiration = models.DateField(null=True, blank=True)
    fichier = models.FileField(upload_to=chemin_fichier, blank=True)
    statut = models.CharField(max_length=8, choices=STATUTS, default='soumis')
    motif_rejet = models.CharField(max_length=200, blank=True)
    valide_par = models.ForeignKey(settings.AUTH_USER_MODEL, null=True, blank=True, on_delete=models.SET_NULL, related_name='+')
    valide_le = models.DateTimeField(null=True, blank=True)
    date_depot = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ['id']
        constraints = [
            models.CheckConstraint(
                condition=(Q(engin__isnull=False) & Q(conducteur__isnull=True)) | (Q(engin__isnull=True) & Q(conducteur__isnull=False)),
                name='un_document_porte_sur_un_engin_ou_un_conducteur'),
        ]

    def __str__(self):
        return f'{self.type} {self.numero}'
