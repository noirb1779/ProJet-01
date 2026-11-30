"""Construction et envoi du récapitulatif email des alertes.

L'envoi passe exclusivement par la couche email de Django : le backend
(SMTP SendGrid, backend SendGrid dédié, console en développement, etc.) est
choisi dans les settings, jamais dans le code métier.
"""

from django.conf import settings
from django.core.mail import EmailMultiAlternatives
from django.utils import timezone
from django.utils.html import escape


def _nombre_max_offres():
    return max(1, getattr(settings, 'ALERTE_EMAIL_MAX_OFFRES', 10))


def _date_offre(offre):
    date = offre.date_publication
    if date is None and getattr(offre, 'date_creation', None):
        date = offre.date_creation.date()
    return date.strftime('%d/%m/%Y') if date else 'date inconnue'


def _lien_offre(offre):
    if offre.source_url:
        return offre.source_url
    base = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173').rstrip('/')
    return f'{base}/offres'


def construire_recap(alerte, offres):
    """Prépare (objet, corps texte, corps HTML) pour un lot d'offres."""
    offres = list(offres)[:_nombre_max_offres()]
    prefixe = getattr(settings, 'ALERTE_EMAIL_SUBJECT_PREFIX', '[Stage Up] ')
    sujet = f"{prefixe}{len(offres)} nouvelle(s) offre(s) pour « {alerte.nom} »"

    lignes_texte = [
        f"Bonjour {alerte.etudiant.prenom or ''},".strip(),
        '',
        f"{len(offres)} nouvelle(s) offre(s) correspondent à votre alerte « {alerte.nom} » :",
        '',
    ]
    lignes_html = [
        '<div style="font-family:Arial,sans-serif;color:#1f2937;line-height:1.5">',
        f'<p>Bonjour {escape(alerte.etudiant.prenom or "")},</p>',
        f'<p>{len(offres)} nouvelle(s) offre(s) correspondent à votre alerte '
        f'« <strong>{escape(alerte.nom)}</strong> » :</p>',
        '<ul style="padding-left:18px">',
    ]

    for offre in offres:
        entreprise = offre.entreprise.company if offre.entreprise_id else 'Entreprise inconnue'
        lignes_texte.extend(
            [
                f"- {offre.titre} — {entreprise}",
                f"  {offre.type_offre} | {offre.sector or 'Secteur non renseigné'} "
                f"| {offre.location or 'Lieu non renseigné'} | {_date_offre(offre)}",
                f"  Voir l'offre : {_lien_offre(offre)}",
                '',
            ]
        )
        lignes_html.append(
            '<li style="margin-bottom:14px">'
            f'<strong>{escape(offre.titre)}</strong> — {escape(entreprise)}<br>'
            f'{escape(offre.type_offre)} | {escape(offre.sector or "Secteur non renseigné")} '
            f'| {escape(offre.location or "Lieu non renseigné")} | {escape(_date_offre(offre))}<br>'
            f'<a href="{escape(_lien_offre(offre))}">Voir l\'offre</a>'
            '</li>'
        )

    lignes_texte.extend(
        [
            'Vous recevez cet email car vous êtes abonné aux alertes Stage Up.',
            'Vous pouvez désactiver cette alerte depuis votre tableau de bord.',
        ]
    )
    lignes_html.extend(
        [
            '</ul>',
            '<p>Vous recevez cet email car vous êtes abonné aux alertes Stage Up.<br>'
            'Vous pouvez désactiver cette alerte depuis votre tableau de bord.</p>',
            '</div>',
        ]
    )

    return sujet, '\n'.join(lignes_texte), ''.join(lignes_html)


def envoyer_recap(alerte, offres):
    """Envoie le récapitulatif et renvoie le nombre d'offres effectivement incluses."""
    offres = list(offres)[:_nombre_max_offres()]
    if not offres:
        return 0

    sujet, corps_texte, corps_html = construire_recap(alerte, offres)
    expediteur = getattr(settings, 'ALERTE_EMAIL_FROM', None) or settings.DEFAULT_FROM_EMAIL
    message = EmailMultiAlternatives(sujet, corps_texte, expediteur, [alerte.email])
    message.attach_alternative(corps_html, 'text/html')
    message.send(fail_silently=False)
    return len(offres)
