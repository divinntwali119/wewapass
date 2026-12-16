"""Les engins déjà en base ont un QR en circulation : ils restent reconnus. Chaque conducteur est rattaché à son propriétaire."""
from django.db import migrations
from django.utils import timezone


def reprendre(apps, schema_editor):
    Engin = apps.get_model('engins', 'Engin')
    Affectation = apps.get_model('engins', 'Affectation')
    Utilisateur = apps.get_model('comptes', 'Utilisateur')
    Engin.objects.filter(dossier='en_attente').update(dossier='reconnu', reconnu_le=timezone.now())
    for a in Affectation.objects.select_related('engin').order_by('id'):
        Utilisateur.objects.filter(id=a.conducteur_id, cree_par__isnull=True).update(cree_par_id=a.engin.proprietaire_id)


class Migration(migrations.Migration):
    dependencies = [('engins', '0002_engin_dossier_engin_motif_refus_engin_reconnu_le_and_more'), ('comptes', '0002_utilisateur_cree_par_and_more')]
    operations = [migrations.RunPython(reprendre, migrations.RunPython.noop)]
