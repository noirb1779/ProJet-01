"""Retire les offres qui ont atteint 8 jours (nouvelles arrivées -> rouge).

Usage :
    python manage.py supprimer_offres_anciennes
    python manage.py supprimer_offres_anciennes --jours 8 --sec
    python manage.py supprimer_offres_anciennes --toutes

Seules les offres importées par le scraper sont traitées par défaut : les offres
créées depuis le site ne sont pas supprimées sans l'option ``--toutes``.
Le fichier ``scraper/output/offres.json`` est nettoyé en même temps que la base
pour éviter qu'un prochain ``--send-only`` ne réimporte les offres supprimées.
"""

import csv
import json
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction

from api.models import Offre

COLUMNS = [
    "source_key", "source_name", "source_url", "titre", "description",
    "type_offre", "entreprise", "location", "country", "sector", "salary",
    "duration", "date_publication",
]


def date_effective(offre):
    """Date de publication si présente, sinon date d'ajout sur la plateforme."""
    if offre.date_publication:
        return offre.date_publication
    return offre.date_creation.date()


class Command(BaseCommand):
    help = "Supprime automatiquement les offres anciennes (8 jours et plus)."

    def add_arguments(self, parser):
        parser.add_argument(
            '--jours', type=int, default=8,
            help='Âge en jours à partir duquel une offre est supprimée (défaut : 8).',
        )
        parser.add_argument(
            '--toutes', action='store_true',
            help='Traiter aussi les offres créées depuis le site.',
        )
        parser.add_argument(
            '--sec', action='store_true',
            help='Simulation : afficher les offres concernées sans rien supprimer.',
        )
        parser.add_argument(
            '--output', default=None,
            help='Dossier de sortie du scraper (défaut : scraper/output).',
        )

    def handle(self, *args, **options):
        age = max(1, options['jours'])
        seuil = date.today() - timedelta(days=age)
        offres = Offre.objects.all() if options['toutes'] else Offre.objects.filter(is_scraped=True)

        a_supprimer = [
            offre for offre in offres.only(
                'id', 'source_key', 'titre', 'date_publication', 'date_creation'
            ).iterator()
            if date_effective(offre) <= seuil
        ]

        if not a_supprimer:
            self.stdout.write('Aucune offre à supprimer (seuil : %s).' % seuil.isoformat())
            return

        self.stdout.write(
            '%d offre(s) concernée(s) (publiées/ajoutées le %s ou avant).'
            % (len(a_supprimer), seuil.isoformat())
        )
        if options['sec']:
            for offre in a_supprimer[:20]:
                self.stdout.write('  - %s | %s' % (offre.titre, date_effective(offre)))
            self.stdout.write('Mode simulation : aucune suppression.')
            return

        ids = [offre.id for offre in a_supprimer]
        cles = {offre.source_key for offre in a_supprimer if offre.source_key}
        with transaction.atomic():
            supprimees, _ = Offre.objects.filter(id__in=ids).delete()

        self.nettoyer_fichiers(cles, options['output'])
        self.stdout.write(self.style.SUCCESS('%d offre(s) supprimée(s).' % supprimees))

    def nettoyer_fichiers(self, cles, output=None):
        """Retire les offres supprimées de offres.json et offres.csv."""
        if not cles:
            return
        dossier = Path(output) if output else Path(settings.BASE_DIR).resolve().parent / 'scraper' / 'output'
        chemin_json = dossier / 'offres.json'
        if not chemin_json.exists():
            return
        try:
            donnees = json.loads(chemin_json.read_text(encoding='utf-8'))
        except (OSError, ValueError) as erreur:
            self.stderr.write('offres.json illisible : %s' % erreur)
            return

        restantes = [
            offre for offre in donnees if offre.get('source_key') not in cles
        ]
        chemin_json.write_text(
            json.dumps(restantes, ensure_ascii=False, indent=2), encoding='utf-8'
        )

        chemin_csv = dossier / 'offres.csv'
        if chemin_csv.exists():
            with chemin_csv.open('w', encoding='utf-8-sig', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=COLUMNS, extrasaction='ignore')
                writer.writeheader()
                writer.writerows(restantes)
        self.stdout.write('Fichiers du scraper nettoyés : %d offre(s) restante(s).' % len(restantes))
