"""
Validateurs de contenu pour la communauté.

Complément du moteur de rendu (``render.py``) : ici on *rejette* les entrées
dont le contenu n'est que du code exécutable ou du HTML actif, afin de ne pas
encombrer la base de données avec des contenus invalides.
"""

from rest_framework import serializers

from .render import sanitize_text


def validate_community_content(value, field_name="contenu"):
    """Valider qu'un texte contient encore du contenu après filtrage strict.

    :returns: le texte d'origine (le rendu structuré se chargera du nettoyage
              à la lecture, ce qui préserve l'historique de saisie).
    :raises serializers.ValidationError: si le contenu est vide ou ne contient
        aucun texte lisible après suppression du code exécutable / HTML.
    """
    if not value or not value.strip():
        raise serializers.ValidationError(f"Le {field_name} ne peut pas être vide.")

    safe = sanitize_text(value)
    if not safe:
        raise serializers.ValidationError(
            f"Le {field_name} ne peut pas contenir uniquement du code ou du HTML."
        )
    return value
