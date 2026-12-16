from datetime import date, timedelta
from io import StringIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.management import call_command
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from certification import emission, signature
from comptes.models import JournalAudit, Utilisateur
from controles.models import Controle
from documents.models import Document, TypeDocument
from engins.models import Engin
from notifications.models import Rappel
from notifications.rappels import envoyer_rappels
from notifications.sms import EnvoyeurConsole

DEMO = {'proprietaire': '+243810000001', 'conducteur': '+243820000011', 'agent': '+243830000001',
        'gestionnaire': '+243840000001'}
MDP = 'demo-wewa-2026'
PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 50


@override_settings(CLE_SIGNATURE=signature.nouvelle_cle(), MODE_DEMO=True)
class Base(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command('charger_demo', stdout=StringIO())

    def setUp(self):
        from django.core.cache import cache
        cache.clear()   # les essais de connexion ratés sont comptés dans le cache : on repart de zéro à chaque test

    def entrer(self, role):
        self.client.logout()
        assert self.client.login(username=DEMO[role], password=MDP)

    def engin(self, plaque):
        return Engin.objects.get(plaque=plaque)


class Authentification(Base):
    def test_connexion_par_telephone(self):
        r = self.client.post(reverse('connexion'), {'telephone': '0820 000 011', 'mot_de_passe': MDP})
        self.assertRedirects(r, reverse('mon_statut'))

    def test_mauvais_mot_de_passe(self):
        r = self.client.post(reverse('connexion'), {'telephone': DEMO['agent'], 'mot_de_passe': 'faux'})
        self.assertContains(r, 'incorrect')

    def test_next_externe_ignore(self):
        r = self.client.post(reverse('connexion'), {'telephone': DEMO['agent'], 'mot_de_passe': MDP, 'next': 'https://evil.example/'})
        self.assertRedirects(r, reverse('scanner'))

    def test_inscription_cree_un_proprietaire_et_ignore_tout_autre_role(self):
        # Même si quelqu'un envoie role=conducteur ou gestionnaire, seul un propriétaire peut naître d'une inscription.
        for role, tel in (('conducteur', '899 111 222'), ('gestionnaire', '899 111 223')):
            r = self.client.post(reverse('inscription'), {'prenom': 'Aimé', 'nom': 'Zola', 'telephone': tel,
                                                          'mot_de_passe': 'Un-mot-de-passe-solide-9', 'role': role, 'district': 'Funa'})
            self.assertRedirects(r, reverse('mes_engins'))
            self.client.logout()
        self.assertEqual(set(Utilisateur.objects.filter(telephone__in=['+243899111222', '+243899111223']).values_list('role', flat=True)),
                         {'proprietaire'})

    def test_la_page_d_inscription_ne_propose_plus_conducteur(self):
        self.assertNotContains(self.client.get(reverse('inscription')), 'value="conducteur"')

    def test_inscription_refuse_numero_pris_et_mot_de_passe_faible(self):
        r = self.client.post(reverse('inscription'), {'prenom': 'A', 'nom': 'B', 'telephone': '810000001', 'mot_de_passe': 'abc', 'role': 'proprietaire'})
        self.assertContains(r, 'déjà un compte')
        r = self.client.post(reverse('inscription'), {'prenom': 'A', 'nom': 'B', 'telephone': '899000000', 'mot_de_passe': '12345678', 'role': 'proprietaire'})
        self.assertEqual(Utilisateur.objects.filter(telephone='+243899000000').count(), 0)
        self.assertEqual(r.status_code, 200)

    def test_role_non_autorise_est_renvoye_chez_lui(self):
        self.entrer('conducteur')
        self.assertRedirects(self.client.get(reverse('tableau')), reverse('mon_statut'))
        self.assertRedirects(self.client.get(reverse('api_scans')), reverse('mon_statut'))

    def test_anonyme_renvoye_vers_connexion(self):
        r = self.client.get(reverse('mes_engins'))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse('connexion'), r['Location'])

    def test_deconnexion_exige_post(self):
        self.entrer('agent')
        self.assertEqual(self.client.get(reverse('deconnexion')).status_code, 405)
        self.client.post(reverse('deconnexion'))
        self.assertEqual(self.client.get(reverse('scanner')).status_code, 302)

    @override_settings(MODE_DEMO=False)
    def test_demo_absente_hors_mode_demo(self):
        self.assertEqual(self.client.get(reverse('demo', args=['agent'])).status_code, 404)

    @override_settings(MODE_DEMO=True)
    def test_demo_ouvre_le_compte_du_role(self):
        self.assertRedirects(self.client.get(reverse('demo', args=['gestionnaire'])), reverse('tableau'))


class PagesAccessibles(Base):
    def test_chaque_espace_repond(self):
        pages = {'proprietaire': ['mes_engins', 'ajouter_engin'], 'conducteur': ['mon_statut', 'mes_controles', 'deposer_permis', 'signaler'],
                 'agent': ['scanner', 'historique'],
                 'gestionnaire': ['tableau', 'file_validation', 'engins', 'signalements', 'carte', 'api_scans']}
        for role, noms in pages.items():
            self.entrer(role)
            for nom in noms:
                with self.subTest(role=role, page=nom):
                    self.assertEqual(self.client.get(reverse(nom)).status_code, 200)

    def test_pages_publiques(self):
        for nom in ('accueil', 'connexion', 'inscription'):
            self.assertEqual(self.client.get(reverse(nom)).status_code, 200)

    def test_detail_engin_proprietaire(self):
        self.entrer('proprietaire')
        e = self.engin('1234 AB/01')
        for nom in ('engin', 'deposer_document', 'carte_qr'):
            self.assertEqual(self.client.get(reverse(nom, args=[e.id])).status_code, 200)


class Isolation(Base):
    def test_un_proprietaire_ne_voit_pas_l_engin_d_un_autre(self):
        self.entrer('proprietaire')
        autre = self.engin('4410 GH/01')   # appartient à un autre propriétaire
        for nom in ('engin', 'deposer_document', 'carte_qr'):
            self.assertEqual(self.client.get(reverse(nom, args=[autre.id])).status_code, 404)
        self.assertEqual(self.client.post(reverse('vol', args=[autre.id]), {'vole': '1'}).status_code, 404)
        autre.refresh_from_db()
        self.assertFalse(autre.est_vole)

    def test_liste_limitee_aux_engins_du_proprietaire(self):
        self.entrer('proprietaire')
        r = self.client.get(reverse('mes_engins'))
        self.assertContains(r, '1234 AB/01')
        self.assertNotContains(r, '4410 GH/01')

    def test_un_agent_ne_voit_pas_le_scan_d_un_autre(self):
        autre = Utilisateur.objects.create_user('+243830000009', 'x', nom='Z', prenom='Y', role='agent')
        c = Controle.objects.create(agent=autre, statut_constate='vert')
        self.entrer('agent')
        self.assertEqual(self.client.get(reverse('resultat', args=[c.id])).status_code, 404)

    def test_fichier_reserve_aux_personnes_autorisees(self):
        self.entrer('proprietaire')
        e = self.engin('1234 AB/01')
        r = self.client.post(reverse('deposer_document', args=[e.id]), {
            'type': 'vignette', 'numero': 'V-1', 'emission': '2026-01-01', 'expiration': '2027-01-01',
            'fichier': SimpleUploadedFile('v.png', PNG, 'image/png')})
        self.assertEqual(r.status_code, 302)
        d = Document.objects.filter(numero='V-1').get()
        self.assertEqual(self.client.get(reverse('fichier_document', args=[d.id])).status_code, 200)
        self.entrer('gestionnaire')
        self.assertEqual(self.client.get(reverse('fichier_document', args=[d.id])).status_code, 200)
        self.entrer('conducteur')   # le conducteur d'un autre engin
        self.assertEqual(self.client.get(reverse('fichier_document', args=[d.id])).status_code, 404)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('fichier_document', args=[d.id])).status_code, 404)


class PageVerification(Base):
    def test_ne_montre_aucune_donnee_personnelle(self):
        e = self.engin('1234 AB/01')
        r = self.client.get(reverse('verification', args=[e.certificat.jeton]))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, '1234 AB/01')
        for secret in ('Kabeya', 'Mutombo', 'Mbuyi', 'Kalala', '+243', 'LWB'):
            self.assertNotContains(r, secret)

    def test_faux_qr(self):
        r = self.client.get(reverse('verification', args=['n-importe-quoi']))
        self.assertContains(r, 'QR non reconnu', status_code=404)

    def test_qr_revoque(self):
        e = self.engin('1234 AB/01')
        ancien = e.certificat.jeton
        emission.revoquer_et_reemettre(e)
        self.assertContains(self.client.get(reverse('verification', args=[ancien])), 'Certificat révoqué', status_code=404)
        e.certificat.refresh_from_db()
        self.assertEqual(self.client.get(reverse('verification', args=[e.certificat.jeton])).status_code, 200)


class Controles(Base):
    def scanner(self, jeton, **plus):
        self.entrer('agent')
        r = self.client.post(reverse('scanner'), {'code': jeton, **plus})
        return r, Controle.objects.order_by('-id').first()

    def test_scan_avec_position(self):
        r, c = self.scanner(self.engin('1234 AB/01').certificat.jeton, lat='-4.3035', lon='15.3125', precision='10')
        self.assertRedirects(r, reverse('resultat', args=[c.id]))
        self.assertEqual((c.statut_constate, c.lieu), ('vert', 'Gare centrale'))

    def test_scan_sans_position_reste_enregistre(self):
        _, c = self.scanner(self.engin('1234 AB/01').certificat.jeton)
        self.assertIsNone(c.latitude)

    def test_position_hors_limites_ignoree(self):
        _, c = self.scanner(self.engin('1234 AB/01').certificat.jeton, lat='999', lon='15', precision='10')
        self.assertIsNone(c.latitude)

    def test_faux_qr_enregistre(self):
        _, c = self.scanner('faux', lat='-4.3', lon='15.3')
        self.assertEqual(c.statut_constate, 'inconnu')
        self.assertIsNone(c.engin)

    def test_engin_vole_donne_l_alerte(self):
        _, c = self.scanner(self.engin('7714 MN/01').certificat.jeton, lat='-4.3', lon='15.3')
        self.assertTrue(c.est_vole)
        self.assertEqual(c.statut_constate, 'rouge')

    def test_adresse_complete_acceptee(self):
        _, c = self.scanner('http://exemple.cd/v/' + self.engin('1234 AB/01').certificat.jeton + '/')
        self.assertEqual(c.statut_constate, 'vert')

    def test_cas_de_demonstration(self):
        attendu = {'1234 AB/01': 'vert', '2087 CD/01': 'orange', '3311 EF/01': 'rouge', '6603 KL/01': 'rouge'}
        for plaque, statut in attendu.items():
            _, c = self.scanner(self.engin(plaque).certificat.jeton)
            self.assertEqual(c.statut_constate, statut, plaque)


class ValidationDocuments(Base):
    def test_depot_validation_puis_vert(self):
        e = self.engin('8825 OP/01')   # propriétaire n°2
        self.client.logout()
        self.client.login(username='+243810000002', password=MDP)
        # le gestionnaire valide les pièces en attente de cet engin
        self.entrer('gestionnaire')
        for d in Document.objects.filter(engin=e, statut='soumis'):
            self.assertEqual(self.client.post(reverse('fiche_document', args=[d.id]), {'decision': 'valider'}).status_code, 302)
        self.assertFalse(Document.objects.filter(engin=e, statut='soumis').exists())

    def test_rejet_exige_un_motif(self):
        self.entrer('gestionnaire')
        d = Document.objects.filter(statut='soumis').first()
        r = self.client.post(reverse('fiche_document', args=[d.id]), {'decision': 'rejeter', 'motif': ''})
        self.assertContains(r, 'motif')
        d.refresh_from_db()
        self.assertEqual(d.statut, 'soumis')
        self.client.post(reverse('fiche_document', args=[d.id]), {'decision': 'rejeter', 'motif': 'Illisible'})
        d.refresh_from_db()
        self.assertEqual((d.statut, d.motif_rejet), ('rejete', 'Illisible'))
        self.assertTrue(JournalAudit.objects.filter(action='rejet').exists())

    def test_depot_valide_les_entrees(self):
        self.entrer('proprietaire')
        e = self.engin('1234 AB/01')
        url = reverse('deposer_document', args=[e.id])
        base = {'type': 'vignette', 'numero': 'N', 'emission': '2026-05-01', 'expiration': '2027-05-01'}
        cas = {
            'sans fichier': (base, None),
            'extension': (base, SimpleUploadedFile('a.exe', b'MZ', 'application/octet-stream')),
            'faux png': (base, SimpleUploadedFile('a.png', b'pas une image', 'image/png')),
            'trop gros': (base, SimpleUploadedFile('a.pdf', b'%PDF-' + b'0' * (5 * 1024 * 1024), 'application/pdf')),
            'dates inversées': ({**base, 'expiration': '2026-01-01'}, SimpleUploadedFile('a.png', PNG)),
            'date absurde': ({**base, 'emission': 'hier'}, SimpleUploadedFile('a.png', PNG)),
        }
        avant = Document.objects.count()
        for nom, (champs, fichier) in cas.items():
            donnees = {**champs, **({'fichier': fichier} if fichier else {})}
            r = self.client.post(url, donnees)
            self.assertEqual(r.status_code, 200, nom)
        self.assertEqual(Document.objects.count(), avant)


class Carte(Base):
    def test_ouverture_de_la_carte_est_journalisee(self):
        self.entrer('gestionnaire')
        self.client.get(reverse('carte'))
        self.assertTrue(JournalAudit.objects.filter(action='ouverture_carte').exists())

    def test_api_filtre_en_base(self):
        self.entrer('gestionnaire')
        j = self.client.get(reverse('api_scans'), {'periode': '7j', 'statut': 'vert'}).json()
        self.assertTrue(all(f['properties']['statut'] == 'vert' for f in j['features']))
        self.assertEqual(j['compteurs']['total'], j['compteurs']['vert'])


class Rappels(Base):
    def test_seuils_et_pas_de_doublon(self):
        envoyeur = EnvoyeurConsole()
        premier = envoyer_rappels(envoyeur)
        self.assertGreater(premier, 0)     # l'assurance de 2087 CD/01 expire dans 9 jours → seuil 30
        self.assertEqual(envoyer_rappels(envoyeur), 0)
        self.assertEqual(Rappel.objects.filter(seuil_jours=30).count(), premier)

    def test_seuil_le_plus_serre(self):
        d = Document.objects.filter(engin__plaque='2087 CD/01', type__code='assurance').get()
        d.date_expiration = timezone.localdate() + timedelta(days=3)
        d.save()
        envoyer_rappels(EnvoyeurConsole())
        self.assertTrue(Rappel.objects.filter(document=d, seuil_jours=7).exists())
        self.assertFalse(Rappel.objects.filter(document=d, seuil_jours=30).exists())

    def test_document_echu_ou_non_valide_sans_rappel(self):
        Document.objects.update(date_expiration=timezone.localdate() - timedelta(days=1))
        self.assertEqual(envoyer_rappels(EnvoyeurConsole()), 0)


class Signature(Base):
    def test_jeton_falsifie_refuse(self):
        j = self.engin('1234 AB/01').certificat.jeton
        self.assertEqual(emission.verifier(j[:-3] + 'AAA')[1], 'inconnu')
        self.assertEqual(emission.verifier('')[1], 'inconnu')



class Pwa(TestCase):
    def test_manifeste_icones_et_installation(self):
        r = self.client.get('/manifest.webmanifest')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Content-Type'], 'application/manifest+json')
        m = r.json()
        self.assertEqual(m['display'], 'standalone')
        self.assertEqual(m['start_url'], '/?source=pwa')
        self.assertTrue(any(i['sizes'] == '512x512' and i['purpose'] == 'maskable' for i in m['icons']))

    def test_service_worker_a_la_racine(self):
        r = self.client.get('/sw.js')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r['Service-Worker-Allowed'], '/')
        self.assertIn('/hors-ligne/', r.content.decode())

    def test_page_hors_ligne_et_balises_sur_l_accueil(self):
        self.assertContains(self.client.get('/hors-ligne/'), 'Pas de connexion')
        accueil = self.client.get('/').content.decode()
        self.assertIn('rel="manifest"', accueil)
        self.assertIn('apple-touch-icon', accueil)



class Parcours(Base):
    """Le propriétaire dépose, le gestionnaire reconnaît, puis seulement le propriétaire crée son conducteur."""
    MDP_PROVISOIRE = 'Provisoire-Wewa-77'

    def _nouvel_engin(self):
        self.entrer('proprietaire')
        self.client.post(reverse('ajouter_engin'), {'type': 'moto', 'plaque': '9999 ZZ/01', 'chassis': 'LWBNEUF00001KIN',
                                                    'marque': 'Honda', 'couleur': 'Bleue', 'district': 'Funa'})
        return Engin.objects.get(plaque='9999 ZZ/01')

    def _documents_valides(self, engin):
        from interface import donnees
        gest = Utilisateur.objects.get(telephone=DEMO['gestionnaire'])
        jour = timezone.localdate()
        for t in TypeDocument.objects.filter(actif=True, obligatoire=True, porte_sur='engin'):
            d = donnees.deposer(t.code, engin.id, 'N-1', jour - timedelta(days=5), jour + timedelta(days=300))
            donnees.decider(d['id'], True, acteur=gest)

    def test_un_nouvel_engin_n_a_ni_qr_ni_conducteur_possible(self):
        engin = self._nouvel_engin()
        self.assertEqual(engin.dossier, 'en_attente')
        self.assertFalse(hasattr(engin, 'certificat'))
        r = self.client.post(reverse('ajouter_conducteur', args=[engin.id]), {
            'prenom': 'Paul', 'nom': 'Ilunga', 'telephone': '899 300 400', 'mot_de_passe': self.MDP_PROVISOIRE})
        self.assertContains(r, 'reconnu par le gestionnaire')
        self.assertFalse(Utilisateur.objects.filter(telephone='+243899300400').exists())
        self.assertRedirects(self.client.get(reverse('carte_qr', args=[engin.id])), reverse('engin', args=[engin.id]))

    def test_le_gestionnaire_ne_reconnait_pas_sans_documents(self):
        engin = self._nouvel_engin()
        self.entrer('gestionnaire')
        self.client.post(reverse('engin_supervision', args=[engin.id]), {'dossier': 'reconnaitre'})
        engin.refresh_from_db()
        self.assertEqual(engin.dossier, 'en_attente')

    def test_reconnaissance_emet_le_qr_et_ouvre_l_ajout_du_conducteur(self):
        engin = self._nouvel_engin()
        self._documents_valides(engin)
        self.entrer('gestionnaire')
        self.client.post(reverse('engin_supervision', args=[engin.id]), {'dossier': 'reconnaitre'})
        engin.refresh_from_db()
        self.assertEqual(engin.dossier, 'reconnu')
        self.assertTrue(hasattr(engin, 'certificat'))
        self.assertTrue(JournalAudit.objects.filter(action='engin_reconnu').exists())
        # Le propriétaire crée alors le compte de son conducteur.
        self.entrer('proprietaire')
        r = self.client.post(reverse('ajouter_conducteur', args=[engin.id]), {
            'prenom': 'Paul', 'nom': 'Ilunga', 'telephone': '899 300 400', 'mot_de_passe': self.MDP_PROVISOIRE})
        self.assertRedirects(r, reverse('engin', args=[engin.id]))
        paul = Utilisateur.objects.get(telephone='+243899300400')
        self.assertEqual((paul.role, paul.cree_par.telephone, paul.doit_changer_mot_de_passe),
                         ('conducteur', DEMO['proprietaire'], True))
        self.assertTrue(engin.affectations.filter(conducteur=paul, date_fin__isnull=True).exists())

    def test_le_conducteur_choisit_son_mot_de_passe_avant_de_travailler(self):
        engin = self._nouvel_engin()
        self._documents_valides(engin)
        self.entrer('gestionnaire')
        self.client.post(reverse('engin_supervision', args=[engin.id]), {'dossier': 'reconnaitre'})
        self.entrer('proprietaire')
        self.client.post(reverse('ajouter_conducteur', args=[engin.id]), {
            'prenom': 'Paul', 'nom': 'Ilunga', 'telephone': '899 300 400', 'mot_de_passe': self.MDP_PROVISOIRE})
        self.client.logout()
        r = self.client.post(reverse('connexion'), {'telephone': '899300400', 'mot_de_passe': self.MDP_PROVISOIRE})
        self.assertRedirects(r, reverse('mon_statut'), fetch_redirect_response=False)
        # Tant qu'il n'a pas choisi, tout l'envoie vers la page du mot de passe.
        self.assertRedirects(self.client.get(reverse('mon_statut')), reverse('changer_mot_de_passe'))
        r = self.client.post(reverse('changer_mot_de_passe'), {'nouveau': 'Mon-vrai-mot-de-passe-42', 'confirmation': 'autre'})
        self.assertContains(r, 'pas identiques')
        r = self.client.post(reverse('changer_mot_de_passe'), {'nouveau': 'Mon-vrai-mot-de-passe-42', 'confirmation': 'Mon-vrai-mot-de-passe-42'})
        self.assertRedirects(r, reverse('mon_statut'))
        self.assertEqual(self.client.get(reverse('mon_statut')).status_code, 200)

    def test_dossier_refuse_puis_nouvelle_piece_repasse_en_examen(self):
        from interface import donnees
        engin = self._nouvel_engin()
        self.entrer('gestionnaire')
        self.client.post(reverse('engin_supervision', args=[engin.id]), {'dossier': 'refuser', 'motif': 'Photos illisibles'})
        engin.refresh_from_db()
        self.assertEqual((engin.dossier, engin.motif_refus), ('refuse', 'Photos illisibles'))
        t = TypeDocument.objects.filter(porte_sur='engin', obligatoire=True).first()
        donnees.deposer(t.code, engin.id, 'N-2', timezone.localdate() - timedelta(days=1), timezone.localdate() + timedelta(days=90))
        engin.refresh_from_db()
        self.assertEqual(engin.dossier, 'en_attente')

    def test_un_proprietaire_ne_peut_pas_prendre_le_conducteur_d_un_autre(self):
        engin = self._nouvel_engin()
        self._documents_valides(engin)
        self.entrer('gestionnaire')
        self.client.post(reverse('engin_supervision', args=[engin.id]), {'dossier': 'reconnaitre'})
        self.entrer('proprietaire')
        # 820 000 014 est le conducteur d'un autre propriétaire de la démonstration.
        r = self.client.post(reverse('changer_conducteur', args=[engin.id]), {'telephone': '820000014'}, follow=True)
        self.assertContains(r, 'Aucun de vos conducteurs')
        self.assertFalse(engin.affectations.exists())


class Agents(Base):
    def _creer(self, **surcharge):
        champs = {'prenom': 'Joël', 'nom': 'Kasa', 'telephone': '830 000 777', 'matricule': 'PCR-0777', 'service': 'pcr',
                  'district': 'Funa', 'mot_de_passe': 'Agent-Provisoire-55'}
        champs.update(surcharge)
        self.entrer('gestionnaire')
        return self.client.post(reverse('nouvel_agent'), champs)

    def test_seul_le_gestionnaire_cree_un_agent(self):
        r = self._creer()
        self.assertRedirects(r, reverse('agents'))
        agent = Utilisateur.objects.get(telephone='+243830000777')
        self.assertEqual((agent.role, agent.profil_agent.matricule, agent.doit_changer_mot_de_passe), ('agent', 'PCR-0777', True))
        for role in ('proprietaire', 'conducteur', 'agent'):
            self.entrer(role)
            self.assertEqual(self.client.get(reverse('agents')).status_code, 302)
            self.assertEqual(self.client.post(reverse('nouvel_agent'), {'prenom': 'X'}).status_code, 302)
        self.assertEqual(Utilisateur.objects.filter(role='agent').count(), 2)

    def test_matricule_et_numero_doivent_etre_uniques(self):
        self._creer()
        r = self._creer(telephone='830 000 778')
        self.assertContains(r, 'matricule existe déjà')
        r = self._creer(matricule='PCR-0778')
        self.assertContains(r, 'déjà un compte')

    def test_agent_coupe_ne_peut_plus_se_connecter(self):
        self._creer()
        agent = Utilisateur.objects.get(telephone='+243830000777')
        self.entrer('gestionnaire')
        self.client.post(reverse('agents'), {'id': agent.id, 'action': 'desactiver'})
        self.client.logout()
        r = self.client.post(reverse('connexion'), {'telephone': '830000777', 'mot_de_passe': 'Agent-Provisoire-55'})
        self.assertContains(r, 'incorrect')
        self.entrer('gestionnaire')
        self.client.post(reverse('agents'), {'id': agent.id, 'action': 'activer'})
        self.client.logout()
        r = self.client.post(reverse('connexion'), {'telephone': '830000777', 'mot_de_passe': 'Agent-Provisoire-55'})
        self.assertRedirects(r, reverse('scanner'), fetch_redirect_response=False)

    def test_le_journal_est_reserve_au_gestionnaire(self):
        self._creer()
        self.assertContains(self.client.get(reverse('journal')), 'Agent créé')
        self.entrer('proprietaire')
        self.assertEqual(self.client.get(reverse('journal')).status_code, 302)

    def test_le_proprietaire_gere_seulement_ses_conducteurs(self):
        self.entrer('proprietaire')
        mien = Utilisateur.objects.get(telephone='+243820000011')      # conducteur du propriétaire 001
        autre = Utilisateur.objects.get(telephone='+243820000013')     # conducteur du propriétaire 002
        self.client.post(reverse('conducteurs'), {'id': mien.id, 'action': 'reinitialiser', 'mot_de_passe': 'Nouveau-Provisoire-31'})
        self.client.post(reverse('conducteurs'), {'id': autre.id, 'action': 'desactiver'})
        mien.refresh_from_db(); autre.refresh_from_db()
        self.assertTrue(mien.check_password('Nouveau-Provisoire-31') and mien.doit_changer_mot_de_passe)
        self.assertTrue(autre.is_active)


class Verrouillage(Base):
    def test_cinq_mots_de_passe_faux_bloquent_le_numero(self):
        for _ in range(5):
            self.client.post(reverse('connexion'), {'telephone': DEMO['agent'], 'mot_de_passe': 'faux'})
        r = self.client.post(reverse('connexion'), {'telephone': DEMO['agent'], 'mot_de_passe': MDP})
        self.assertContains(r, 'Trop d’essais')


class AppInstallee(Base):
    def test_l_app_installee_envoie_une_personne_connectee_dans_son_espace(self):
        self.entrer('conducteur')
        self.assertRedirects(self.client.get('/?source=pwa'), reverse('mon_statut'))
        # Dans un navigateur (sans source=pwa), l'accueil reste le site.
        self.assertEqual(self.client.get('/').status_code, 200)

    def test_l_app_installee_garde_l_accueil_pour_les_visiteurs(self):
        r = self.client.get('/?source=pwa')
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, 'app-accueil')

    def test_barre_d_onglets_et_nom_de_l_application_dans_les_espaces(self):
        for role, onglet in (('gestionnaire', 'Carte'), ('agent', 'Scanner'), ('conducteur', 'Statut'), ('proprietaire', 'Engins')):
            self.entrer(role)
            page = self.client.get(reverse({'gestionnaire': 'tableau', 'agent': 'scanner', 'conducteur': 'mon_statut',
                                           'proprietaire': 'mes_engins'}[role]))
            self.assertContains(page, 'barre-onglets')
            self.assertContains(page, f'<span>{onglet}</span>')
            self.assertContains(page, '<b>Wewa Pass</b>')


class Notifications(Base):
    def test_la_cloche_remplace_le_theme_dans_la_barre_du_haut_et_le_theme_passe_dans_le_menu(self):
        self.entrer('proprietaire')
        page = self.client.get(reverse('mes_engins')).content.decode()
        self.assertIn('class="cloche"', page)
        self.assertEqual(page.count('data-theme'), 1)          # un seul interrupteur : celui du menu

    def test_le_proprietaire_est_prevenu_d_une_decision_sur_ses_documents(self):
        from interface import donnees
        engin = self.engin('1234 AB/01')
        doc = Document.objects.filter(engin=engin).first()
        gest = Utilisateur.objects.get(telephone=DEMO['gestionnaire'])
        donnees.decider(doc.id, False, 'Photo floue', acteur=gest)
        self.entrer('proprietaire')
        page = self.client.get(reverse('notifications'))
        self.assertContains(page, 'Document rejeté')
        self.assertContains(page, 'Photo floue')

    def test_les_nouveautes_se_vident_apres_lecture(self):
        self.entrer('gestionnaire')
        avant = self.client.get(reverse('tableau')).context['nb_notifications']
        self.assertGreater(int(avant), 0)                      # des documents attendent le gestionnaire
        self.client.get(reverse('notifications'))
        self.assertEqual(int(self.client.get(reverse('tableau')).context['nb_notifications']), 0)

    def test_chaque_role_ouvre_sa_boite(self):
        for role in ('proprietaire', 'conducteur', 'agent', 'gestionnaire'):
            self.entrer(role)
            self.assertEqual(self.client.get(reverse('notifications')).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('notifications')).status_code, 302)


class ControlesMaison(Base):
    def test_toutes_les_pages_chargent_les_controles_aux_couleurs_de_l_app(self):
        # Listes déroulantes et calendriers du système sont remplacés par controles.js, sur le site comme dans l'application.
        self.assertContains(self.client.get(reverse('inscription')), 'js/controles.js')
        self.entrer('gestionnaire')
        for nom in ('tableau', 'engins', 'carte', 'nouvel_agent'):
            self.assertContains(self.client.get(reverse(nom)), 'js/controles.js')


class Profil(Base):
    PNG = b'\x89PNG\r\n\x1a\n' + b'0' * 64

    def test_chaque_role_a_sa_page_de_profil_et_ses_onglets(self):
        attendu = {'proprietaire': ('Engins', 'Conducteurs'), 'conducteur': ('Contrôles', 'Documents'),
                   'agent': ('Scans', 'Activité'), 'gestionnaire': ('Agents', 'Journal')}
        for role, onglets in attendu.items():
            self.entrer(role)
            page = self.client.get(reverse('profil'))
            self.assertEqual(page.status_code, 200)
            for o in onglets:
                self.assertContains(page, f'<span>{o}</span>')
            for code in ('activite', 'inconnu'):          # un onglet inconnu retombe sur le premier
                self.assertEqual(self.client.get(reverse('profil'), {'onglet': code}).status_code, 200)
        self.client.logout()
        self.assertEqual(self.client.get(reverse('profil')).status_code, 302)

    def test_modifier_le_profil_et_refuser_un_pdf(self):
        import tempfile
        with tempfile.TemporaryDirectory() as dossier, override_settings(MEDIA_ROOT=dossier):
            self.entrer('conducteur')
            r = self.client.post(reverse('modifier_profil'), {'prenom': 'Jo', 'nom': 'Kabeya', 'postnom': 'M', 'district': 'Funa'})
            self.assertRedirects(r, reverse('profil'))
            u = Utilisateur.objects.get(telephone=DEMO['conducteur'])
            self.assertEqual((u.prenom, u.district), ('Jo', 'Funa'))
            pdf = SimpleUploadedFile('cv.pdf', b'%PDF-1.4 ...')
            r = self.client.post(reverse('modifier_profil'), {'prenom': 'Jo', 'nom': 'Kabeya', 'photo': pdf})
            self.assertContains(r, 'JPG ou PNG')
            r = self.client.post(reverse('modifier_profil'), {'prenom': '', 'nom': 'Kabeya'})
            self.assertContains(r, 'Champ obligatoire')

    def test_la_photo_n_est_rendue_qu_aux_personnes_autorisees(self):
        import tempfile
        with tempfile.TemporaryDirectory() as dossier, override_settings(MEDIA_ROOT=dossier):
            self.entrer('conducteur')
            self.client.post(reverse('modifier_profil'), {'prenom': 'Jonathan', 'nom': 'Kabeya',
                                                          'photo': SimpleUploadedFile('moi.png', self.PNG)})
            cond = Utilisateur.objects.get(telephone=DEMO['conducteur'])
            self.assertTrue(cond.photo)
            url = reverse('photo_profil', args=[cond.id])
            self.assertEqual(self.client.get(url).status_code, 200)             # lui-même
            for role in ('agent', 'gestionnaire', 'proprietaire'):              # agent, gestionnaire, propriétaire qui l'a créé
                self.entrer(role)
                self.assertEqual(self.client.get(url).status_code, 200, role)
            autre = Utilisateur.objects.get(telephone='+243810000002')          # un autre propriétaire
            self.client.logout()
            self.client.force_login(autre)
            self.assertEqual(self.client.get(url).status_code, 404)
            self.client.logout()
            self.assertEqual(self.client.get(url).status_code, 302)
