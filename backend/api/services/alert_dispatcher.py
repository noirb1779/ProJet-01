"""Orchestration : nouvelles offres -> alertes correspondantes -> emails.

Le dispatcher est le seul point à appeler depuis le code applicatif (import du
scraper, commande de maintenance, tâche périodique...). Il garantit qu'une
offre n'est notifiée qu'une seule fois par alerte et qu'une panne email ne
casse jamais l'import des offres.
"""

import logging

from django.conf import settings
from django.utils import timezone

from ..models import AlerteEnvoi, AlerteOffre, Offre
from .alert_email import envoyer_recap
from .alert_matching import offre_correspond_a_alerte

logger = logging.getLogger(__name__)


def _delai_minimal_secondes():
    minutes = getattr(settings, 'ALERTE_MIN_INTERVAL_MINUTES', 0)
    return max(0, int(minutes)) * 60


def dispatch_alerts_for_import(offre_ids):
    """Wrapper sans exception, pensé pour un callback ``transaction.on_commit``."""
    if not offre_ids:
        return None
    try:
        return dispatch_alerts_for_offres(offre_ids)
    except Exception:
        logger.exception("Échec global de la distribution des alertes")
        return None


def dispatch_alerts_for_offres(offres, force=False):
    """Notifie les alertes actives pour les offres fournies.

    ``offres`` peut contenir des instances ``Offre`` ou des identifiants.
    Renvoie un dictionnaire de statistiques (aucune exception propagée).
    """
    if not getattr(settings, 'ALERTE_EMAIL_ENABLED', True):
        return {'alertes_traitees': 0, 'emails_envoyes': 0, 'offres_notifiees': 0, 'erreurs': 0}

    offre_ids = [offre.pk if isinstance(offre, Offre) else offre for offre in offres]
    offre_ids = list(dict.fromkeys(offre_ids))
    if not offre_ids:
        return {'alertes_traitees': 0, 'emails_envoyes': 0, 'offres_notifiees': 0, 'erreurs': 0}

    offres = list(Offre.objects.filter(pk__in=offre_ids).select_related('entreprise'))
    if not offres:
        return {'alertes_traitees': 0, 'emails_envoyes': 0, 'offres_notifiees': 0, 'erreurs': 0}

    statistiques = {
        'alertes_traitees': 0,
        'emails_envoyes': 0,
        'offres_notifiees': 0,
        'erreurs': 0,
    }
    maintenant = timezone.now()
    delai_minimal = _delai_minimal_secondes()

    alertes = AlerteOffre.objects.filter(est_active=True).select_related('etudiant')
    for alerte in alertes:
        if (
            not force
            and alerte.derniere_notification
            and (maintenant - alerte.derniere_notification).total_seconds() < delai_minimal
        ):
            continue

        deja_envoyees = set(
            AlerteEnvoi.objects.filter(
                alerte=alerte, offre_id__in=offre_ids
            ).values_list('offre_id', flat=True)
        )
        correspondantes = [
            offre
            for offre in offres
            if offre.pk not in deja_envoyees and offre_correspond_a_alerte(alerte, offre)
        ]
        if not correspondantes:
            continue

        statistiques['alertes_traitees'] += 1
        try:
            envoye = envoyer_recap(alerte, correspondantes)
        except Exception:
            logger.exception("Échec de l'envoi de l'alerte %s", alerte.pk)
            statistiques['erreurs'] += 1
            continue

        date_envoi = timezone.now()
        AlerteEnvoi.objects.bulk_create(
            [AlerteEnvoi(alerte=alerte, offre=offre) for offre in correspondantes],
            ignore_conflicts=True,
        )
        AlerteOffre.objects.filter(pk=alerte.pk).update(derniere_notification=date_envoi)
        statistiques['emails_envoyes'] += 1
        statistiques['offres_notifiees'] += envoye

    return statistiques
