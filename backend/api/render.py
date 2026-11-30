"""
Moteur de rendu de commentaires pour l'application communautaire Stage Up.

Rôle
----
Structurer chaque entrée utilisateur (post ou commentaire) en extrayant :
  * le texte brut (après filtrage strict),
  * les liens hypertextes,
  * les métadonnées des pièces jointes / blocs multimédia.

Le contenu textuel est impérativement séparé des blocs multimédia. La sortie
est un dictionnaire (sérialisable en JSON) avec les champs standards :
``auteur``, ``horodatage``, ``corps_du_message``, ``urls`` et ``multimedia``.

Sécurité
--------
Un filtre strict est appliqué *avant* toute finalisation :
  * suppression des balises HTML dangereuses (script, iframe, object, ...),
  * suppression des gestionnaires d'événements (onclick, onerror, ...),
  * suppression des protocoles exécutables (javascript:, vbscript:, data:),
  * suppression de tout code exécutable résiduel.

Seul du texte inerte est conservé. Aucun HTML n'est réémit : le frontend
reste responsable de l'échappement final (voir ``escapeHtml`` dans
``communaute.html``).
"""

import re
from html import unescape

# --------------------------------------------------------------------------- #
# Motifs de filtrage / détection
# --------------------------------------------------------------------------- #

# Balises pouvant exécuter du code ou injecter du contenu actif.
_DANGEROUS_TAGS_RE = re.compile(
    r"<\s*/?\s*"
    r"(script|iframe|object|embed|style|link|meta|base|form|svg|math|"
    r"template|applet|frame|frameset|audio|video|source|track|img|input)\b"
    r"[^>]*>",
    re.IGNORECASE | re.DOTALL,
)

# Fermetures de balises dangereuses sans attribut (cas où l'ouverture a déjà
# été retirée mais où le texte ``</script>`` resterait lisible par un navigateur).
_DANGLING_CLOSE_RE = re.compile(
    r"<\s*/\s*(script|iframe|object|embed|style|svg|math|template)\s*>",
    re.IGNORECASE,
)

# Contenu des balises actives : supprimé en entier (y compris le texte qu'elles
# contiennent, ex. ``alert(1)`` dans ``<script>alert(1)</script>``).
_SCRIPT_CONTENT_RE = re.compile(
    r"<\s*(script|style|iframe|object|embed|noscript|template)\b[^>]*>"
    r".*?<\s*/\s*\1\s*>",
    re.IGNORECASE | re.DOTALL,
)

# Toute balise HTML restante est retirée : on ne garde que le texte brut.
_ANY_TAG_RE = re.compile(r"<[^>]*>", re.DOTALL)

# Gestionnaires d'événements : onclick="...", onError = '...', etc.
_EVENT_HANDLER_RE = re.compile(
    r"\bon[a-z]{3,}\s*=\s*(?:\"[^\"]*\"|'[^']*'|[^\s>]+)",
    re.IGNORECASE,
)

# Protocoles exécutables, y compris lorsqu'ils sont entourés d'espaces ou
# partiellement encodés (ex. ``java\tscript:``).
_EXECUTABLE_PROTOCOL_RE = re.compile(
    r"\b(?:java\s*script|vbscript|data|livescript|mocha)\s*:",
    re.IGNORECASE,
)

# Expressions CSS pouvant exécuter du code (exprésion IE, -moz-binding).
_CSS_EXPRESSION_RE = re.compile(
    r"(?:expression\s*\(|-moz-binding\s*:|behavior\s*:)",
    re.IGNORECASE,
)

# URLs HTTP(S) — délimitées par l'espace ou une guillemet.
_URL_RE = re.compile(
    r"https?://[^\s<>\"'\[\]]+",
    re.IGNORECASE,
)

# Syntaxe BBCode simple pour les pièces jointes : [img]...[/img],
# [video description="..."]...[/video], [file:pdf]...[/file], etc.
_MEDIA_RE = re.compile(
    r"\[(?P<kind>img|image|video|audio|file|document|pdf|link)"
    r"(?P<attrs>[^\]]*)\]"
    r"(?P<value>.+?)"
    r"\[/\1\]",
    re.IGNORECASE | re.DOTALL,
)

# Extensions de fichiers reconnues comme média lorsqu'une URL est nue.
_MEDIA_EXTENSIONS = {
    "image": {"png", "jpg", "jpeg", "gif", "webp", "svg", "bmp", "avif"},
    "video": {"mp4", "webm", "ogv", "mov", "m4v", "avi", "mkv"},
    "audio": {"mp3", "wav", "ogg", "m4a", "flac", "aac"},
    "file": {
        "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx",
        "txt", "csv", "zip", "rar", "7z", "tar", "gz",
    },
}

# Attribut ``description="..."`` ou ``desc=...`` dans la balise d'ouverture.
_DESC_ATTR_RE = re.compile(
    r"(?:description|desc|title)\s*=\s*(?:\"(?P<double>[^\"]*)\"|"
    r"'(?P<single>[^']*)'|(?P<bare>[^\s]+))",
    re.IGNORECASE,
)

# Type forcé via ``[file:pdf]``.
_TYPE_HINT_RE = re.compile(r":\s*([a-z0-9]+)", re.IGNORECASE)

# Longueur maximale d'un corps de message (garde-fou mémoire).
_MAX_BODY_LENGTH = 20_000


# --------------------------------------------------------------------------- #
# Filtrage de sécurité
# --------------------------------------------------------------------------- #

def sanitize_text(raw):
    """Ne conserve que du texte inerte, sans aucun code exécutable.

    La stratégie est volontairement radicale : tout HTML est supprimé. Le
    texte est décodé une fois (``&amp;`` -> ``&``) puis les séquences
    potentiellement actives sont neutralisées. Le résultat ne contient ni
    balise, ni gestionnaire d'événement, ni protocole exécutable.
    """
    if raw is None:
        return ""
    text = str(raw)

    # 1. Retirer les blocs/fragments HTML actifs avant toute autre opération.
    text = _SCRIPT_CONTENT_RE.sub(" ", text)
    text = _DANGEROUS_TAGS_RE.sub(" ", text)
    text = _DANGLING_CLOSE_RE.sub(" ", text)

    # 2. Décoder les entités pour ne pas laisser passer du HTML encodé, puis
    #    supprimer les éventuelles balises révélées par ce décodage.
    text = unescape(text)
    text = _SCRIPT_CONTENT_RE.sub(" ", text)
    text = _DANGEROUS_TAGS_RE.sub(" ", text)
    text = _ANY_TAG_RE.sub(" ", text)

    # 3. Neutraliser les vecteurs d'exécution résiduels.
    text = _EVENT_HANDLER_RE.sub(" ", text)
    text = _CSS_EXPRESSION_RE.sub(" ", text)
    text = _EXECUTABLE_PROTOCOL_RE.sub(" ", text)

    # 4. Normaliser les espaces tout en préservant les retours à la ligne.
    lines = [re.sub(r"[ \t\f\v]+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(lines).strip()
    return cleaned[:_MAX_BODY_LENGTH]


def _is_safe_url(url):
    """Vrai si l'URL utilise un protocole inerte (http/https uniquement)."""
    candidate = unescape(url).strip()
    if _EXECUTABLE_PROTOCOL_RE.search(candidate):
        return False
    return candidate.lower().startswith(("http://", "https://"))


# --------------------------------------------------------------------------- #
# Extraction des liens et des médias
# --------------------------------------------------------------------------- #

def extract_urls(text):
    """Extraire les URLs sûres, dédupliquées, dans l'ordre d'apparition."""
    urls = []
    seen = set()
    for match in _URL_RE.finditer(text):
        url = match.group(0).rstrip(").,;:!?")
        if not _is_safe_url(url):
            continue
        if url not in seen:
            seen.add(url)
            urls.append(url)
    return urls


def _description_from_attrs(attrs, fallback=""):
    """Lire l'attribut de description d'une balise multimédia."""
    match = _DESC_ATTR_RE.search(attrs or "")
    if not match:
        return fallback.strip()
    value = match.group("double") or match.group("single") or match.group("bare") or ""
    return sanitize_text(value)[:300]


def _media_type(kind, attrs, value):
    """Déterminer le type normalisé d'un bloc multimédia."""
    kind = (kind or "").lower()

    hint_match = _TYPE_HINT_RE.search((attrs or "").split()[0] if attrs else "")
    hint = hint_match.group(1).lower() if hint_match else ""

    if kind in ("img", "image") or hint in _MEDIA_EXTENSIONS["image"]:
        return "image"
    if kind == "video" or hint in _MEDIA_EXTENSIONS["video"]:
        return "video"
    if kind == "audio" or hint in _MEDIA_EXTENSIONS["audio"]:
        return "audio"
    if kind in ("pdf", "document") or hint == "pdf":
        return "file"

    # Inférer depuis l'extension de l'URL.
    path = value.split("?", 1)[0].split("#", 1)[0]
    extension = path.rsplit(".", 1)[-1].lower() if "." in path else ""
    for media_type, extensions in _MEDIA_EXTENSIONS.items():
        if extension in extensions:
            return media_type
    # Une URL sans extension connue n'est pas une pièce jointe, sauf si la
    # balise BBCode déclare explicitement un fichier.
    return "file" if kind == "file" else "link"


def extract_media(text):
    """Extraire les blocs multimédia et les retirer du texte.

    Retourne ``(texte_sans_media, liste_multimedia)``. Chaque objet
    multimédia contient ``type``, ``url``, ``description`` et ``source``.
    """
    multimedia = []

    def _replace(match):
        kind = match.group("kind")
        attrs = match.group("attrs") or ""
        raw_value = (match.group("value") or "").strip()

        # Une balise peut contenir du texte de description avant l'URL.
        value = raw_value
        url_match = _URL_RE.search(raw_value)
        if url_match:
            value = url_match.group(0).rstrip(").,;:!?")

        description = _description_from_attrs(attrs)
        if not description:
            # Le texte entourant l'URL sert de description par défaut.
            surrounding = _ANY_TAG_RE.sub(" ", raw_value)
            if url_match:
                surrounding = surrounding.replace(url_match.group(0), " ")
            description = sanitize_text(surrounding)[:300]

        if not _is_safe_url(value):
            # Contenu injecté : on le supprime purement et simplement.
            return " "

        multimedia.append({
            "type": _media_type(kind, attrs, value),
            "url": value,
            "description": description,
            "source": "bbcode",
        })
        return " "

    # 1. Les blocs BBCode sont traités en priorité et retirés du texte.
    cleaned = _MEDIA_RE.sub(_replace, text)

    # 2. Les URL nues restantes pointant vers un fichier média sont comptées
    #    comme pièces jointes, sans être retirées du texte (ce sont des liens).
    known_urls = {item["url"] for item in multimedia}
    for url in extract_urls(cleaned):
        if url in known_urls:
            continue
        media_type = _media_type("", "", url)
        if media_type in ("image", "video", "audio", "file"):
            multimedia.append({
                "type": media_type,
                "url": url,
                "description": "",
                "source": "url",
            })
            known_urls.add(url)

    # Dédupliquer par (type, url) en conservant l'ordre.
    unique = []
    seen = set()
    for item in multimedia:
        key = (item["type"], item["url"])
        if key not in seen:
            seen.add(key)
            unique.append(item)
    return cleaned, unique


# --------------------------------------------------------------------------- #
# API publique
# --------------------------------------------------------------------------- #

def render_entry(auteur, horodatage, contenu):
    """Structurer une entrée utilisateur en JSON standardisé.

    :param auteur: nom lisible de l'auteur (chaîne ou ``None``).
    :param horodatage: date ISO-8601 (chaîne) ou objet ``datetime``.
    :param contenu: texte brut saisi par l'utilisateur.
    :returns: dictionnaire avec les clés ``auteur``, ``horodatage``,
              ``corps_du_message``, ``urls`` et ``multimedia``.
    """
    if hasattr(horodatage, "isoformat"):
        horodatage = horodatage.isoformat()
    horodatage = sanitize_text(horodatage)

    # 1. Filtrage strict avant toute extraction ou finalisation.
    safe_text = sanitize_text(contenu)

    # 2. Séparation du texte et des blocs multimédia.
    body, multimedia = extract_media(safe_text)

    # 3. Extraction des URLs (après nettoyage, sur le corps texte final),
    #    enrichie des URLs des pièces jointes.
    urls = extract_urls(body)
    for item in multimedia:
        if item["url"] not in urls:
            urls.append(item["url"])

    # 4. Normalisation finale du corps.
    body = re.sub(r"[ \t]{2,}", " ", body).strip()

    return {
        "auteur": sanitize_text(auteur) or "Anonyme",
        "horodatage": horodatage,
        "corps_du_message": body,
        "urls": urls,
        "multimedia": multimedia,
    }
