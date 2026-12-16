import re

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin
from django.db import models
from django.utils import timezone

DISTRICTS = ['Lukunga', 'Tshangu', 'Mont-Amba', 'Funa']


def normaliser_telephone(texte):
    """+243XXXXXXXXX à partir de ce que la personne tape, ou None s'il manque des chiffres."""
    chiffres = re.sub(r'\D', '', texte or '')
    return f'+243{chiffres[-9:]}' if len(chiffres) >= 9 else None


def telephone_lisible(telephone):
    """+243 820 000 011"""
    c = telephone[-9:]
    return f'+243 {c[:3]} {c[3:6]} {c[6:]}'


class GestionnaireUtilisateurs(BaseUserManager):
    use_in_migrations = True

    def create_user(self, telephone, password=None, **extra):
        normalise = normaliser_telephone(telephone)
        if not normalise:
            raise ValueError('Le téléphone doit avoir au moins 9 chiffres.')
        utilisateur = self.model(telephone=normalise, **extra)
        utilisateur.set_password(password)
        utilisateur.save(using=self._db)
        return utilisateur

    def create_superuser(self, telephone, password=None, **extra):
        extra.setdefault('role', 'gestionnaire')
        extra.update(is_staff=True, is_superuser=True)
        return self.create_user(telephone, password, **extra)


class Utilisateur(AbstractBaseUser, PermissionsMixin):
    ROLES = [('conducteur', 'Conducteur'), ('proprietaire', 'Propriétaire'),
             ('agent', 'Agent de contrôle'), ('gestionnaire', 'Gestionnaire')]
    telephone = models.CharField('téléphone', max_length=13, unique=True)
    nom = models.CharField(max_length=60)
    postnom = models.CharField(max_length=60, blank=True)
    prenom = models.CharField('prénom', max_length=60)
    role = models.CharField(max_length=14, choices=ROLES)
    photo = models.FileField(upload_to='photos/', blank=True)
    district = models.CharField(max_length=12, choices=[(d, d) for d in DISTRICTS], blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    date_creation = models.DateTimeField(default=timezone.now)
    # Les conducteurs sont créés par leur propriétaire, les agents par le gestionnaire : on garde qui a créé le compte.
    cree_par = models.ForeignKey('self', null=True, blank=True, on_delete=models.SET_NULL, related_name='comptes_crees')
    doit_changer_mot_de_passe = models.BooleanField(default=False)
    notifications_vues_le = models.DateTimeField(null=True, blank=True)

    objects = GestionnaireUtilisateurs()
    USERNAME_FIELD = 'telephone'
    REQUIRED_FIELDS = ['nom', 'prenom']

    class Meta:
        verbose_name = 'utilisateur'

    def __str__(self):
        return f'{self.nom_complet} ({self.telephone})'

    @property
    def nom_complet(self):
        return f'{self.prenom} {self.nom}'.strip()

    @property
    def telephone_lisible(self):
        return telephone_lisible(self.telephone)


class ProfilAgent(models.Model):
    SERVICES = [('police', 'Police'), ('pcr', 'PCR'), ('transports', 'Division des transports')]
    utilisateur = models.OneToOneField(Utilisateur, on_delete=models.CASCADE, related_name='profil_agent')
    matricule = models.CharField(max_length=20, unique=True)
    service = models.CharField(max_length=12, choices=SERVICES)
    actif = models.BooleanField(default=True)

    def __str__(self):
        return f'{self.utilisateur.nom_complet} ({self.matricule})'


class JournalAudit(models.Model):
    """Une ligne pour chaque action sensible : qui, quoi, sur quel objet."""
    acteur = models.ForeignKey(Utilisateur, null=True, on_delete=models.SET_NULL, related_name='+')
    action = models.CharField(max_length=40)
    objet_type = models.CharField(max_length=40, blank=True)
    objet_id = models.PositiveBigIntegerField(null=True, blank=True)
    details = models.JSONField(default=dict, blank=True)
    cree_le = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ['-cree_le']
        verbose_name_plural = 'journal d’audit'

    def __str__(self):
        return f'{self.cree_le:%d/%m/%Y %H:%M} {self.action}'


def journaliser(acteur, action, objet=None, **details):
    JournalAudit.objects.create(
        acteur=acteur if getattr(acteur, 'pk', None) else None, action=action,
        objet_type=type(objet).__name__ if objet is not None else '', objet_id=getattr(objet, 'pk', None), details=details)
