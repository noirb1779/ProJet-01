from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase

from .models import Entreprise, Etudiant, Offre


class StatsTests(TestCase):
    def setUp(self):
        self.client = Client()

        self.approved = Entreprise.objects.create(
            company='ACME',
            email='rh@acme.test',
            mot_de_passe=make_password('secret'),
            is_approved=True,
        )
        self.pending = Entreprise.objects.create(
            company='En attente',
            email='rh@pending.test',
            mot_de_passe=make_password('secret'),
        )
        Etudiant.objects.create(
            nom='Doe',
            prenom='Jane',
            email='jane@example.com',
            mot_de_passe=make_password('secret'),
            token='stats-etudiant',
        )
        Offre.objects.create(
            entreprise=self.approved,
            type_offre='Stage',
            titre='Stage développeur',
            description='Développement web',
            source_key='stats-offre-1',
        )
        Offre.objects.create(
            entreprise=self.pending,
            type_offre='Stage',
            titre='Offre non approuvée',
            description='Ne doit pas être comptée',
            source_key='stats-offre-2',
        )

    def test_stats_ne_comptent_que_les_donnees_publiques(self):
        response = self.client.get('/api/stats/')

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json(),
            {'offres': 1, 'entreprises': 1, 'membres': 1},
        )

    def test_stats_refusent_une_autre_methode(self):
        response = self.client.post('/api/stats/')
        self.assertEqual(response.status_code, 405)
