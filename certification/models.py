from django.db import models
from django.utils import timezone


class Certificat(models.Model):
    """Le QR d'un engin. Le statut n'y est jamais stocké : il est calculé à chaque scan."""
    engin = models.OneToOneField('engins.Engin', on_delete=models.CASCADE, related_name='certificat')
    version = models.PositiveIntegerField(default=1)
    emis_le = models.DateTimeField(default=timezone.now)
    jeton = models.CharField(max_length=300, unique=True)

    def __str__(self):
        return f'QR de {self.engin} (v{self.version})'
