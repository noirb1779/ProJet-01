"""Distribution manuelle ou planifiée des alertes d'offres.

Usage :
    python manage.py envoyer_alertes
    python manage.py envoyer_alertes --jours 30 --limite 500
    python manage.py envoyer_alertes --force
"""

from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db.models import Q
from django.utils import timezone

from api.models import Offre
from api.services.alert_dispatcher import dispatch_alerts_for_offres


class Command(BaseCommand):
    help = "Envoie les récapitulatifs d'alertes pour les offres récentes non déjà notifiées."

    def add_arguments(self, parser):
        parser.add_argument('--jours', type=int, default=7, help='Fenêtre d’offres à considérer.')
        parser.add_argument('--limite', type=int, default=200, help='Nombre maximal d’offres.')
        parser.add_argument(
            '--force',
            action='store_true',
            help='Ignorer le délai minimal entre deux emails par alerte.',
        )

    def handle(self, *args, **options):
        maintenant = timezone.now()
        depuis = maintenant - timedelta(days=max(1, options['jours']))
        offres = list(
            Offre.objects.filter(
                Q(date_creation__gte=depuis) | Q(date_publication__gte=depuis.date())
            )
            .order_by('-date_creation')[: max(1, options['limite'])]
        )

        if not offres:
            self.stdout.write('Aucune offre récente à notifier.')
            return

        if not getattr(settings, 'ALERTE_EMAIL_ENABLED', True):
            self.stdout.write('Alertes email désactivées (ALERTE_EMAIL_ENABLED=False).')
            return

        resultat = dispatch_alerts_for_offres(offres, force=options['force'])
        self.stdout.write(
            self.style.SUCCESS(
                'Alertes traitées : {alertes_traitees} | emails envoyés : {emails_envoyes} '
                '| offres notifiées : {offres_notifiees} | erreurs : {erreurs}'.format(**resultat)
            )
        )
