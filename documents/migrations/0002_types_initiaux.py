from django.db import migrations

# À confirmer auprès de l'administration : permis, vignette, assurance, contrôle technique, autorisation, taxes, fiche.
TYPES = [
    ('permis', 'Permis de conduire', False, 'conducteur'),
    ('vignette', 'Vignette', True, 'engin'),
    ('assurance', 'Assurance', True, 'engin'),
    ('controle', 'Contrôle technique', False, 'engin'),
    ('autorisation', 'Autorisation de transport', True, 'engin'),
    ('numerotation', 'Taxe de numérotation', True, 'engin'),
    ('stationnement', 'Taxe de stationnement', True, 'engin'),
    ('fiche', 'Fiche de renseignement', True, 'engin'),
]


def charger(apps, schema_editor):
    TypeDocument = apps.get_model('documents', 'TypeDocument')
    for ordre, (code, libelle, feminin, porte_sur) in enumerate(TYPES):
        TypeDocument.objects.update_or_create(code=code, defaults=dict(
            libelle=libelle, feminin=feminin, porte_sur=porte_sur, ordre=ordre, duree_validite_mois=12))


class Migration(migrations.Migration):
    dependencies = [('documents', '0001_initial')]
    operations = [migrations.RunPython(charger, migrations.RunPython.noop)]
