import shutil
import tempfile

from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.test.client import BOUNDARY, MULTIPART_CONTENT, encode_multipart

from .models import Entreprise, Etudiant


MEDIA_TEST_ROOT = tempfile.mkdtemp(prefix='stage-up-photos-')


@override_settings(MEDIA_ROOT=MEDIA_TEST_ROOT)
class PhotoProfilTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.etudiant = Etudiant.objects.create(
            nom='Doe',
            prenom='Jane',
            email='jane@example.com',
            mot_de_passe=make_password('secret'),
            token='photo-etudiant',
        )
        self.entreprise = Entreprise.objects.create(
            first_name='Jean',
            last_name='Dupont',
            email='rh@photo.test',
            job_title='RH',
            company='Photo Corp',
            company_size='1-10',
            industry='Tech',
            mot_de_passe=make_password('secret'),
            token='photo-entreprise',
        )

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(MEDIA_TEST_ROOT, ignore_errors=True)
        super().tearDownClass()

    def test_get_profil_contient_photo_vide(self):
        response = self.client.get(
            '/api/etudiant/profile/', HTTP_AUTHORIZATION='Bearer photo-etudiant'
        )
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()['photo_profil'])

    def test_put_json_reste_compatible(self):
        response = self.client.put(
            '/api/etudiant/profile/',
            data='{"niveau_etude": "Master"}',
            content_type='application/json',
            HTTP_AUTHORIZATION='Bearer photo-etudiant',
        )
        self.assertEqual(response.status_code, 200)
        self.etudiant.refresh_from_db()
        self.assertEqual(self.etudiant.niveau_etude, 'Master')

    def test_upload_photo_etudiant_en_multipart(self):
        photo = SimpleUploadedFile(
            'avatar.png', b'fake-png-content', content_type='image/png'
        )
        response = self.client.put(
            '/api/etudiant/profile/',
            data=encode_multipart(BOUNDARY, {'nom': 'Doe', 'photo_profil': photo}),
            content_type=MULTIPART_CONTENT,
            HTTP_AUTHORIZATION='Bearer photo-etudiant',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.etudiant.refresh_from_db()
        self.assertTrue(self.etudiant.photo_profil.name.startswith('profils/etudiants/'))
        self.assertIn('/media/', response.json()['photo_profil'])

    def test_upload_photo_entreprise_en_multipart(self):
        photo = SimpleUploadedFile('logo.jpg', b'fake-jpg', content_type='image/jpeg')
        response = self.client.put(
            '/api/entreprise/profile/',
            data=encode_multipart(BOUNDARY, {'company': 'Photo Corp', 'photo_profil': photo}),
            content_type=MULTIPART_CONTENT,
            HTTP_AUTHORIZATION='Bearer photo-entreprise',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.entreprise.refresh_from_db()
        self.assertTrue(self.entreprise.photo_profil.name.startswith('profils/entreprises/'))

    def test_refuse_un_fichier_non_image(self):
        photo = SimpleUploadedFile('virus.exe', b'bad', content_type='application/octet-stream')
        response = self.client.put(
            '/api/etudiant/profile/',
            data=encode_multipart(BOUNDARY, {'photo_profil': photo}),
            content_type=MULTIPART_CONTENT,
            HTTP_AUTHORIZATION='Bearer photo-etudiant',
        )
        self.assertEqual(response.status_code, 400)
        self.etudiant.refresh_from_db()
        self.assertFalse(self.etudiant.photo_profil)

    def test_suppression_de_la_photo(self):
        self.etudiant.photo_profil = 'profils/etudiants/ancienne.png'
        self.etudiant.save(update_fields=['photo_profil'])

        response = self.client.put(
            '/api/etudiant/profile/',
            data=encode_multipart(BOUNDARY, {'remove_photo': 'true'}),
            content_type=MULTIPART_CONTENT,
            HTTP_AUTHORIZATION='Bearer photo-etudiant',
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.etudiant.refresh_from_db()
        self.assertFalse(self.etudiant.photo_profil)
        self.assertIsNone(response.json()['photo_profil'])
