import json

from django.contrib.auth.hashers import check_password
from django.test import Client, TestCase

from .models import Entreprise, Etudiant


class RegistrationTests(TestCase):
    def setUp(self):
        self.client = Client()

    def test_inscription_etudiant_avec_telephone(self):
        response = self.client.post(
            '/api/register/etudiant/',
            data=json.dumps({
                'nom': 'Doe',
                'prenom': 'Jane',
                'email': 'jane@example.com',
                'dialCode': '+237',
                'phone': '612345678',
                'mot_de_passe': 'secret123',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201, response.content)
        etudiant = Etudiant.objects.get(email='jane@example.com')
        self.assertEqual(etudiant.phone_number, '+237 612345678')
        self.assertTrue(check_password('secret123', etudiant.mot_de_passe))

    def test_inscription_etudiant_sans_telephone(self):
        response = self.client.post(
            '/api/register/etudiant/',
            data=json.dumps({
                'nom': 'Doe',
                'prenom': 'John',
                'email': 'john@example.com',
                'mot_de_passe': 'secret123',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201, response.content)
        self.assertFalse(Etudiant.objects.get(email='john@example.com').phone_number)

    def test_champ_obligatoire_manquant_donne_un_message_clair(self):
        response = self.client.post(
            '/api/register/entreprise/',
            data=json.dumps({
                'firstName': 'Marie',
                'email': 'rh@tech.test',
                'mot_de_passe': 'secret123',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn('obligatoire', response.json()['error'])
        self.assertFalse(Entreprise.objects.filter(email='rh@tech.test').exists())

    def test_inscription_entreprise_avec_toutes_les_informations(self):
        response = self.client.post(
            '/api/register/entreprise/',
            data=json.dumps({
                'firstName': 'Marie',
                'lastName': 'Martin',
                'email': 'rh@tech.test',
                'dialCode': '+237',
                'phone': '655000111',
                'jobTitle': 'Responsable RH',
                'company': 'Tech Cameroun',
                'companySize': '11-50',
                'industry': 'Informatique',
                'howDidYouHear': 'LinkedIn',
                'mot_de_passe': 'secret123',
            }),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 201, response.content)
        entreprise = Entreprise.objects.get(email='rh@tech.test')
        self.assertEqual(entreprise.first_name, 'Marie')
        self.assertEqual(entreprise.phone_number, '+237 655000111')
        self.assertEqual(entreprise.job_title, 'Responsable RH')
        self.assertEqual(entreprise.company_size, '11-50')
        self.assertEqual(entreprise.industry, 'Informatique')
        self.assertEqual(entreprise.how_did_you_hear, 'LinkedIn')

    def test_profil_etudiant_modifie_le_telephone(self):
        etudiant = Etudiant.objects.create(
            nom='Doe', prenom='Jane', email='jane@example.com',
            mot_de_passe='x', token='tel-etudiant',
        )
        response = self.client.put(
            '/api/etudiant/profile/',
            data=json.dumps({'phone_number': '+237 600000000'}),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer tel-etudiant',
        )
        self.assertEqual(response.status_code, 200, response.content)
        etudiant.refresh_from_db()
        self.assertEqual(etudiant.phone_number, '+237 600000000')
        self.assertEqual(response.json()['phone_number'], '+237 600000000')

    def test_profil_entreprise_modifie_le_telephone(self):
        entreprise = Entreprise.objects.create(
            first_name='Jean', last_name='Dupont', email='rh@tel.test',
            job_title='RH', company='Tel Corp', company_size='1-10',
            industry='Tech', mot_de_passe='x', token='tel-entreprise',
        )
        response = self.client.put(
            '/api/entreprise/profile/',
            data=json.dumps({'phone_number': '+33 612345678'}),
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer tel-entreprise',
        )
        self.assertEqual(response.status_code, 200, response.content)
        entreprise.refresh_from_db()
        self.assertEqual(entreprise.phone_number, '+33 612345678')
