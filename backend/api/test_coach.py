import json

from django.contrib.auth.hashers import make_password
from django.test import Client, TestCase

from .models import DemandeCoach, Etudiant


class DemandeCoachApiTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.etudiant = Etudiant.objects.create(
            nom='Doe',
            prenom='Jane',
            email='jane@example.com',
            mot_de_passe=make_password('secret'),
            token='token-coach',
            phone_number='+22177000000',
        )
        self.payload = {
            'prenom': 'Amina',
            'nom': 'Diallo',
            'email': 'amina@example.com',
            'telephone': '+22177123456',
            'besoin': 'CV',
            'message': 'Je souhaite améliorer mon CV pour un stage en data.',
        }

    def post(self, payload, token=None):
        headers = {'HTTP_AUTHORIZATION': f'Bearer {token}'} if token else {}
        return self.client.post(
            '/api/coach/',
            data=json.dumps(payload),
            content_type='application/json',
            **headers,
        )

    def test_visiteur_anonyme_peut_solliciter_un_coach(self):
        response = self.post(self.payload)

        self.assertEqual(response.status_code, 201)
        demande = DemandeCoach.objects.get()
        self.assertEqual(demande.prenom, 'Amina')
        self.assertEqual(demande.besoin, 'CV')
        self.assertEqual(demande.statut, 'En attente')
        self.assertIsNone(demande.etudiant)
        self.assertEqual(response.json()['statut'], 'En attente')

    def test_donnees_invalides_sont_refusees_sans_creation(self):
        payload = {**self.payload, 'email': 'pas-un-email', 'message': 'court'}

        response = self.post(payload)

        self.assertEqual(response.status_code, 400)
        self.assertIn('email', response.json())
        self.assertIn('message', response.json())
        self.assertEqual(DemandeCoach.objects.count(), 0)

    def test_etudiant_connecte_est_reconnu_et_coordonnees_completees(self):
        payload = {
            key: value
            for key, value in self.payload.items()
            if key not in ('prenom', 'nom', 'email', 'telephone')
        }

        response = self.post(payload, token='token-coach')

        self.assertEqual(response.status_code, 201)
        demande = DemandeCoach.objects.get()
        self.assertEqual(demande.etudiant, self.etudiant)
        self.assertEqual(demande.prenom, 'Jane')
        self.assertEqual(demande.nom, 'Doe')
        self.assertEqual(demande.email, 'jane@example.com')
        self.assertEqual(demande.telephone, '+22177000000')

    def test_coordonnees_envoyees_prennent_le_pas_sur_le_profil(self):
        response = self.post(self.payload, token='token-coach')

        self.assertEqual(response.status_code, 201)
        demande = DemandeCoach.objects.get()
        self.assertEqual(demande.etudiant, self.etudiant)
        self.assertEqual(demande.email, 'amina@example.com')
