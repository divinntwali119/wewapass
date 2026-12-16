from datetime import date, timedelta

from django.test import SimpleTestCase

from certification.services import TypeDocument, calculer_statut

JOUR = date(2026, 12, 14)
TYPES = [
    TypeDocument('permis', 'Permis de conduire', 'conducteur'),
    TypeDocument('assurance', 'Assurance', 'engin', feminin=True),
]


def doc(type_, jours=200, etat='valide'):
    return {'type': type_, 'statut': etat, 'expiration': JOUR + timedelta(days=jours)}


def statut(engin=None, conducteur=True, engin_docs=None, conducteur_docs=None):
    return calculer_statut(
        {'vole': False, 'suspendu': False, **(engin or {})},
        {'id': 1} if conducteur else None,
        [doc('assurance')] if engin_docs is None else engin_docs,
        [doc('permis')] if conducteur_docs is None else conducteur_docs,
        TYPES,
        JOUR,
    )


class StatutTests(SimpleTestCase):
    def test_tout_en_regle_est_vert(self):
        self.assertEqual(statut(), ('vert', []))

    def test_vole_ou_suspendu_est_rouge(self):
        self.assertEqual(statut({'vole': True})[0], 'rouge')
        self.assertEqual(statut({'suspendu': True})[0], 'rouge')

    def test_sans_conducteur_est_rouge(self):
        self.assertIn('Aucun conducteur affecté', statut(conducteur=False)[1])

    def test_document_manquant_est_rouge(self):
        self.assertEqual(statut(engin_docs=[]), ('rouge', ['Assurance : document manquant']))

    def test_document_expire_donne_la_date(self):
        self.assertEqual(statut(engin_docs=[doc('assurance', -12)]), ('rouge', ['Assurance expirée le 02/12/2026']))

    def test_document_en_attente_ou_rejete_est_rouge(self):
        self.assertIn('en attente', statut(engin_docs=[doc('assurance', etat='soumis')])[1][0])
        self.assertIn('rejeté', statut(engin_docs=[doc('assurance', etat='rejete')])[1][0])

    def test_expire_dans_30_jours_est_orange(self):
        self.assertEqual(statut(engin_docs=[doc('assurance', 30)])[0], 'orange')
        self.assertEqual(statut(engin_docs=[doc('assurance', 31)])[0], 'vert')

    def test_le_jour_de_l_expiration_reste_valable(self):
        self.assertEqual(statut(engin_docs=[doc('assurance', 0)])[0], 'orange')

    def test_renouvellement_en_attente_ne_retire_pas_le_document_valide(self):
        self.assertEqual(statut(engin_docs=[doc('assurance'), doc('assurance', 400, 'soumis')])[0], 'vert')
