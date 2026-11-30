"""Comparaison pure entre les préférences d'une alerte et une offre.

Ce module ne dépend que des attributs de l'alerte et de l'offre : il est
facilement testable et peut être réutilisé en dehors du flux d'import.
"""

import unicodedata


def normaliser(valeur):
    """Minuscules, sans accents, pour une comparaison tolérante (Douala/douala)."""
    if not valeur:
        return ''
    texte = unicodedata.normalize('NFKD', str(valeur))
    texte = ''.join(caractere for caractere in texte if not unicodedata.combining(caractere))
    return texte.casefold().strip()


def _contient(source, recherche):
    return normaliser(recherche) in normaliser(source)


def _scinder(valeur):
    return [part.strip() for part in str(valeur or '').split(',') if part.strip()]


def offre_correspond_a_alerte(alerte, offre):
    """Renvoie True si tous les critères renseignés de l'alerte sont satisfaits."""
    mots_cles = _scinder(alerte.mots_cles)
    if mots_cles:
        contenu = ' '.join(
            filtre for filtre in (offre.titre, offre.description, offre.sector) if filtre
        )
        if not all(_contient(contenu, mot) for mot in mots_cles):
            return False

    if alerte.type_offre and normaliser(alerte.type_offre) != normaliser(offre.type_offre):
        return False

    if alerte.secteur and not _contient(offre.sector or '', alerte.secteur):
        return False

    lieux = _scinder(alerte.lieu)
    if lieux and not any(_contient(offre.location or '', lieu) for lieu in lieux):
        return False

    return True
