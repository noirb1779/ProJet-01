from unittest.mock import patch

from django.conf import settings
from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase, override_settings

from .models import AlerteEnvoi, AlerteOffre, Entreprise, Etudiant, Offre
from .services.alert_dispatcher import dispatch_alerts_for_offres

LOCAL_EMAIL = override_settings(EMAIL_BACKEND='django.core.mail.backends.locmem.EmailBackend')


class AlertesBaseTests(TestCase):
    def setUp(self):
        self.etudiant = Etudiant.objects.create(
            nom='Doe',
            prenom='Jane',
            email='jane@example.com',
            mot_de_passe=make_password('secret'),
            token='token-etudiant',
        )
        self.entreprise = Entreprise.objects.create(
            first_name='RH',
            last_name='ACME',
            email='rh@acme.test',
            job_title='Recruteur',
            company='ACME',
            company_size='50',
            industry='Informatique',
            mot_de_passe=make_password('secret'),
            is_approved=True,
        )
        self.offre = Offre.objects.create(
            entreprise=self.entreprise,
            type_offre='Stage',
            titre='Stage développeur Django',
            description='Concevoir des applications web avec Python et Django.',
            location='Douala',
            sector='Informatique',
            source_key='alerte-test-1',
        )
        self.alerte = AlerteOffre.objects.create(
            etudiant=self.etudiant,
            nom='Stage info à Douala',
            email='jane@example.com',
            mots_cles='django, python',
            type_offre='Stage',
            secteur='informatique',
            lieu='douala',
        )


@LOCAL_EMAIL
class MatchingTests(AlertesBaseTests):
    def test_correspondance_tolerant_aux_accents_et_a_la_casse(self):
        self.assertTrue(self.alerte.correspond(self.offre))

    def test_un_critere_non_rempli_exclut_loffre(self):
        self.alerte.lieu = 'Yaoundé'
        self.assertFalse(self.alerte.correspond(self.offre))

        self.alerte.lieu = 'douala'
        self.alerte.mots_cles = 'django, rust'
        self.assertFalse(self.alerte.correspond(self.offre))


@LOCAL_EMAIL
class DispatchTests(AlertesBaseTests):
    def test_envoi_puis_deduplication(self):
        from django.core import mail

        resultat = dispatch_alerts_for_offres([self.offre])
        self.assertEqual(resultat['emails_envoyes'], 1)
        self.assertEqual(resultat['offres_notifiees'], 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn('Stage développeur Django', mail.outbox[0].body)
        self.assertIn('jane@example.com', mail.outbox[0].to)
        self.assertIsNotNone(AlerteOffre.objects.get(pk=self.alerte.pk).derniere_notification)

        deuxieme = dispatch_alerts_for_offres([self.offre])
        self.assertEqual(deuxieme['alertes_traitees'], 0)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(AlerteEnvoi.objects.count(), 1)

    def test_alerte_inactive_est_ignoree(self):
        self.alerte.est_active = False
        self.alerte.save(update_fields=['est_active'])
        resultat = dispatch_alerts_for_offres([self.offre])
        self.assertEqual(resultat['emails_envoyes'], 0)

    def test_erreur_email_ne_casse_pas_le_dispatch(self):
        with self.assertLogs('api.services.alert_dispatcher', level='ERROR'):
            with patch(
                'api.services.alert_dispatcher.envoyer_recap', side_effect=RuntimeError('SMTP down')
            ):
                resultat = dispatch_alerts_for_offres([self.offre])
        self.assertEqual(resultat['erreurs'], 1)
        self.assertEqual(AlerteEnvoi.objects.count(), 0)
        self.assertIsNone(AlerteOffre.objects.get(pk=self.alerte.pk).derniere_notification)

    def test_intervalle_minimal_peut_etre_force(self):
        with override_settings(ALERTE_MIN_INTERVAL_MINUTES=60):
            dispatch_alerts_for_offres([self.offre])
            deuxieme_offre = Offre.objects.create(
                entreprise=self.entreprise,
                type_offre='Stage',
                titre='Stage Django back-end',
                description='Python et Django à Douala.',
                location='Douala',
                sector='Informatique',
                source_key='alerte-test-2',
            )
            self.assertEqual(dispatch_alerts_for_offres([deuxieme_offre])['emails_envoyes'], 0)
            self.assertEqual(
                dispatch_alerts_for_offres([deuxieme_offre], force=True)['emails_envoyes'], 1
            )


@LOCAL_EMAIL
class ImportDeclencheAlerteTests(AlertesBaseTests):
    @override_settings(SCRAPER_API_KEY='cle-de-test')
    def test_import_scrape_envoie_le_recap(self):
        from django.core import mail

        payload = {
            'offres': [
                {
                    'source_key': 'scraper-django-1',
                    'titre': 'Stage développeur Django',
                    'description': 'Application web Python et Django à Douala, secteur Informatique.',
                    'type_offre': 'Stage',
                    'entreprise': 'Nouvelle Boite',
                    'location': 'Douala',
                    'sector': 'Informatique',
                    'source_url': 'https://exemple.test/offre/1',
                }
            ]
        }
        with self.captureOnCommitCallbacks(execute=True):
            response = Client().post(
                '/api/offres/import/',
                payload,
                content_type='application/json',
                HTTP_X_SCRAPER_KEY='cle-de-test',
            )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()['created'], 1)
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(AlerteEnvoi.objects.count(), 1)


@LOCAL_EMAIL
class ApiAlertesTests(AlertesBaseTests):
    def test_acces_anonyme_refuse(self):
        response = Client().get('/api/alertes/')
        self.assertEqual(response.status_code, 403)

    def test_acces_entreprise_refuse(self):
        self.entreprise.token = 'token-entreprise'
        self.entreprise.save(update_fields=['token'])
        headers = {'HTTP_AUTHORIZATION': 'Bearer token-entreprise'}

        lecture = Client().get('/api/alertes/', **headers)
        self.assertEqual(lecture.status_code, 403)

        ecriture = Client().post(
            '/api/alertes/',
            {'nom': 'Alerte entreprise', 'mots_cles': 'python'},
            content_type='application/json',
            **headers,
        )
        self.assertEqual(ecriture.status_code, 403)

    def test_creation_et_desactivation_via_api(self):
        client = Client()
        headers = {'HTTP_AUTHORIZATION': 'Bearer token-etudiant'}

        response = client.get('/api/alertes/', **headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.json()), 1)

        response = client.post(
            '/api/alertes/',
            {'nom': 'Alternance info', 'mots_cles': 'python', 'type_offre': 'Alternance'},
            content_type='application/json',
            **headers,
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertEqual(response.json()['email'], 'jane@example.com')
        alerte_id = response.json()['id']

        response = client.patch(
            f'/api/alertes/{alerte_id}/',
            {'est_active': False},
            content_type='application/json',
            **headers,
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json()['est_active'])

        response = client.delete(f'/api/alertes/{alerte_id}/', **headers)
        self.assertEqual(response.status_code, 204)
        self.assertFalse(AlerteOffre.objects.filter(pk=alerte_id).exists())

    def test_etudiant_ne_peut_pas_modifier_alerte_dun_autre(self):
        autre = Etudiant.objects.create(
            nom='Other', prenom='Other', email='other@example.com',
            mot_de_passe=make_password('secret'), token='token-autre',
        )
        alerte = AlerteOffre.objects.create(etudiant=autre, nom='Autre', email=autre.email)
        response = Client().patch(
            f'/api/alertes/{alerte.pk}/',
            {'est_active': False},
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer token-etudiant',
        )
        self.assertEqual(response.status_code, 404)


class ConfigurationTests(TestCase):
    def test_reglages_sendgrid_presents(self):
        for name in (
            'SENDGRID_API_KEY', 'ALERTE_EMAIL_FROM', 'ALERTE_EMAIL_MAX_OFFRES',
            'ALERTE_NOTIFY_ON_IMPORT', 'FRONTEND_URL',
        ):
            self.assertTrue(hasattr(settings, name), name)
