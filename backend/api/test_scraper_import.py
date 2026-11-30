from django.conf import settings
from django.test import Client, TestCase

from .models import Entreprise, Offre


class ImportOffresTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.payload = {
            "offres": [
                {
                    "source_key": "test-key-1",
                    "source_name": "Test RSS",
                    "source_url": "https://exemple.fr/offres/1",
                    "titre": "Stage développeur web",
                    "description": "Développer une application web en Python et Django.",
                    "type_offre": "Stage",
                    "entreprise": "ACME Test",
                    "location": "Douala",
                    "country": "Cameroun",
                    "sector": "Informatique",
                    "salary": "150000 FCFA",
                    "duration": "6 mois",
                    "date_publication": "2026-11-15",
                }
            ]
        }

    def test_auth_requise(self):
        response = self.client.post(
            "/api/offres/import/", self.payload, content_type="application/json"
        )
        self.assertEqual(response.status_code, 403)

    def test_import_et_mise_a_jour(self):
        headers = {"HTTP_X_SCRAPER_KEY": settings.SCRAPER_API_KEY}
        response = self.client.post(
            "/api/offres/import/", self.payload, content_type="application/json", **headers
        )
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.json()["created"], 1)
        self.assertEqual(Offre.objects.count(), 1)
        self.assertTrue(Offre.objects.first().entreprise.is_scraped)

        payload2 = dict(self.payload)
        payload2["offres"] = [
            dict(self.payload["offres"][0], titre="Stage développeur fullstack")
        ]
        response = self.client.post(
            "/api/offres/import/", payload2, content_type="application/json", **headers
        )
        self.assertEqual(response.json()["updated"], 1)
        self.assertEqual(Offre.objects.count(), 1)
        self.assertEqual(Offre.objects.first().titre, "Stage développeur fullstack")

    def test_offres_publiques(self):
        headers = {"HTTP_X_SCRAPER_KEY": settings.SCRAPER_API_KEY}
        self.client.post(
            "/api/offres/import/", self.payload, content_type="application/json", **headers
        )
        response = self.client.get("/api/offres/public/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()[0]["location"], "Douala")
        self.assertEqual(response.json()[0]["country"], "Cameroun")
        self.assertEqual(response.json()[0]["source_name"], "Test RSS")

        response = self.client.get("/api/entreprises/")
        self.assertEqual(response.json(), [])  # entreprises factices masquées
        self.assertEqual(Entreprise.objects.count(), 1)
