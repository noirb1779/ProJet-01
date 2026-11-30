#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Scraper d'offres de stage / alternance / formation pour Stage Up.

Le script :
  1. lit les sources définies dans sources.json (RSS, JSON, HTML) ;
  2. récupère les annonces (avec respect de robots.txt et délai entre requêtes) ;
  3. nettoie et structure chaque annonce dans un format unique ;
  4. écrit le résultat dans output/offres.json (et offres.csv) ;
  5. optionnellement envoie le tout à l'API Stage Up (`--send`).

Exemples :
    python scraper.py --config sources.json
    python scraper.py --config sources.json --send
    python scraper.py --config sources.json --only "Mon flux RSS" --dry-run
    python scraper.py --country "France" --country "Canada"
    python scraper.py --list-sources
    python scraper.py --list-countries

Dépendances : requests, beautifulsoup4
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import html.entities as html_entities
import json
import os
import re
import sys
import time
import unicodedata
import urllib.robotparser
import xml.etree.ElementTree as ET
from datetime import date, datetime
from email.utils import parsedate_to_datetime
from pathlib import Path
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_CONFIG = BASE_DIR / "sources.json"
DEFAULT_OUTPUT = BASE_DIR / "output"

ALLOWED_TYPES = ("Stage", "Alternance", "Formation", "Emploi")
USER_AGENT = "StageUpScraper/1.0 (+https://stageup.local)"

MOIS_FR = {
    "janvier": 1, "février": 2, "fevrier": 2, "mars": 3, "avril": 4,
    "mai": 5, "juin": 6, "juillet": 7, "août": 8, "aout": 8,
    "septembre": 9, "octobre": 10, "novembre": 11, "décembre": 12,
    "decembre": 12,
}
MOIS_EN = {
    "january": 1, "february": 2, "march": 3, "april": 4, "may": 5,
    "june": 6, "july": 7, "august": 8, "september": 9, "october": 10,
    "november": 11, "december": 12,
}

# Pays (ou zones) reconnus, dans l'ordre de priorité pour la détection.
COUNTRY_ALIASES = {
    "France": [r"\bfrance\b", r"\bfrench\b", r"\bparis\b", r"\blyon\b", r"\bmarseille\b"],
    "États-Unis": [
        r"\bunited states\b", r"\bu\.?s\.?a\.?\b", r"\busa only\b",
        r"\bamericain\b", r"\bamerican\b",
    ],
    "Canada": [r"\bcanada\b", r"\bcanadian\b", r"\btoronto\b", r"\bmontreal\b"],
    "Royaume-Uni": [r"\bunited kingdom\b", r"\buk\b", r"\bbritain\b", r"\blondon\b"],
    "Allemagne": [r"\bgermany\b", r"\bdeutschland\b", r"\bberlin\b"],
    "Espagne": [r"\bspain\b", r"\bespana\b", r"\bmadrid\b"],
    "Italie": [r"\bitaly\b", r"\bitalia\b", r"\brome\b"],
    "Belgique": [r"\bbelgium\b", r"\bbruxelles\b", r"\bbrussels\b"],
    "Suisse": [r"\bswitzerland\b", r"\bsuisse\b", r"\bzurich\b", r"\bgen[eè]ve\b", r"\bgeneva\b"],
    "Pays-Bas": [r"\bnetherlands\b", r"\bholland\b", r"\bamsterdam\b"],
    "Afrique du Sud": [r"\bsouth africa\b", r"\bafrique du sud\b", r"\bjohannesburg\b"],
    "Kenya": [r"\bkenya\b", r"\bnairobi\b"],
    "Nigeria": [r"\bnigeria\b", r"\blagos\b", r"\babuja\b"],
    "Ghana": [r"\bghana\b", r"\baccra\b"],
    "Égypte": [r"\begypt\b", r"\begypte\b", r"\bcairo\b"],
    "Maroc": [r"\bmorocco\b", r"\bmaroc\b", r"\bcasablanca\b"],
    "Algérie": [r"\balgeria\b", r"\balgerie\b", r"\balgiers\b"],
    "Tunisie": [r"\btunisia\b", r"\btunisie\b"],
    "Sénégal": [r"\bsenegal\b", r"\bdakar\b"],
    "Côte d'Ivoire": [r"c[ôo]te d[’']ivoire", r"\bivory coast\b", r"\babidjan\b"],
    "Cameroun": [r"\bcameroon\b", r"\bcameroun\b", r"\bdouala\b", r"\byaounde\b"],
    "Ouganda": [r"\buganda\b", r"\bkampala\b"],
    "Tanzanie": [r"\btanzania\b", r"\bdar es salaam\b"],
    "Rwanda": [r"\brwanda\b", r"\bkigali\b"],
    "Éthiopie": [r"\bethiopia\b", r"\bethiopie\b", r"\baddis ababa\b"],
    "Gabon": [r"\bgabon\b", r"\blibreville\b"],
    "Madagascar": [r"\bmadagascar\b", r"\btananarive\b", r"\bantananarivo\b"],
    "Burkina Faso": [r"\bburkina\b", r"\bouagadougou\b"],
    "République démocratique du Congo": [
        r"\brdc\b", r"\bdr congo\b", r"\bdemocratic republic of the congo\b",
        r"\bkinshasa\b",
    ],
    "République du Congo": [r"\bcongo brazzaville\b", r"\bbrazzaville\b"],
    "Tchad": [r"\btchad\b", r"\btchad\b", r"\bndjamena\b"],
    "Bénin": [r"\bbenin\b", r"\bb[ée]nin\b", r"\bcotonou\b", r"\bporto nov\b"],
    "Togo": [r"\btogo\b", r"\blome\b"],
    "République centrafricaine": [
        r"\bcentrafrique\b", r"\bcentral african republic\b", r"\bbangui\b",
    ],
    "Niger": [r"\bniger\b", r"\bniamey\b"],
    "Burundi": [r"\bburundi\b", r"\bbujumbura\b"],
    "Comores": [r"\bcomoros\b", r"\bcomores\b", r"\bmoroni\b"],
    "Mali": [r"\bmali\b", r"\bbamako\b"],
    "Djibouti": [r"\bdjibouti\b"],
    "Zambie": [r"\bzambia\b", r"\blusaka\b"],
    "Zimbabwe": [r"\bzimbabwe\b", r"\bharare\b"],
    "Namibie": [r"\bnamibia\b", r"\bwindhoek\b"],
    "Mozambique": [r"\bmozambique\b", r"\bmaputo\b"],
    "Malawi": [r"\bmalawi\b", r"\blilongwe\b"],
    "Botswana": [r"\bbotswana\b", r"\bgaborone\b"],
    "Guinée": [r"\bguinea\b", r"\bguin[ée]e\b", r"\bconakry\b"],
    "Sierra Leone": [r"\bsierra leone\b", r"\bfreetown\b"],
    "Somalie": [r"\bsomalia\b", r"\bsomalie\b", r"\bmogadishu\b"],
    "Soudan": [r"\bsudan\b", r"\bkhartoum\b"],
    "Maurice": [r"\bmauritius\b", r"\b[îi]le maurice\b", r"\bport louis\b"],
    "Colombie": [r"\bcolombia\b", r"\bcolombie\b", r"\bbogot[aá]\b"],
    "Kirghizistan": [r"\bkyrgyzstan\b", r"\bkirghizistan\b"],
    "Malaisie": [r"\bmalaysia\b", r"\bmalaisie\b", r"\bkuala lumpur\b"],
    "Taïwan": [r"\btaiwan\b", r"\btaipei\b", r"\bta[iï]wan\b"],
    "Singapour": [r"\bsingapore\b", r"\bsingapour\b"],
    "Portugal": [r"\bportugal\b", r"\blisbon\b", r"\blisbonne\b"],
    "Irlande": [r"\bireland\b", r"\birlande\b", r"\bdublin\b"],
    "International": [
        r"anywhere in the world", r"\bworldwide\b", r"\binternational\b", r"\bglobal\b",
    ],
    "Europe": [r"\beurope\b", r"\beuropean\b"],
    "Afrique": [r"\bafrique\b", r"\bafrica\b"],
    "Amérique": [r"\bam[ée]rique\b", r"\bamerica\b"],
}

COUNTRY_GROUPS = {
    "Afrique": [
        "Afrique", "Afrique du Sud", "Kenya", "Nigeria", "Ghana", "Égypte",
        "Maroc", "Algérie", "Tunisie", "Sénégal", "Côte d'Ivoire", "Cameroun",
        "Ouganda", "Tanzanie", "Rwanda", "Éthiopie", "Gabon", "Madagascar",
        "Burkina Faso", "République démocratique du Congo", "République du Congo",
        "Tchad", "Bénin", "Togo", "République centrafricaine", "Niger", "Burundi",
        "Comores", "Mali", "Djibouti", "Zambie", "Zimbabwe", "Namibie",
        "Mozambique", "Malawi", "Botswana", "Guinée", "Sierra Leone", "Somalie",
        "Soudan", "Maurice",
    ],
    "Europe": [
        "Europe", "France", "Royaume-Uni", "Allemagne", "Espagne", "Italie",
        "Belgique", "Suisse", "Pays-Bas", "Portugal", "Irlande",
    ],
    "Amérique": ["Amérique", "États-Unis", "Canada"],
}


# --------------------------------------------------------------------------- #
# Utilitaires de nettoyage
# --------------------------------------------------------------------------- #

def clean_text(value) -> str:
    """Supprime le HTML, décode les entités et normalise les espaces."""
    if value is None:
        return ""
    if isinstance(value, (list, tuple, set)):
        value = " ".join(str(v) for v in value)
    text = str(value)
    text = html.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    text = text.replace("\xa0", " ").replace("\u200b", "")
    text = re.sub(r"\s+", " ", text).strip()
    return text


def get_path(obj, path):
    """Lit une clé imbriquée dans un dict JSON : 'entreprise.nom' ou 'items[0]'."""
    if not path:
        return None
    current = obj
    for part in str(path).split("."):
        match = re.fullmatch(r"([^\[]+)(?:\[(-?\d+)\])?", part)
        if not match:
            return None
        key, index = match.group(1), match.group(2)
        if isinstance(current, dict):
            current = current.get(key)
        else:
            current = getattr(current, key, None)
        if index is not None and isinstance(current, (list, tuple)):
            i = int(index)
            current = current[i] if i < len(current) else None
        if current is None:
            return None
    return current


def local_name(tag: str) -> str:
    """Retire le namespace XML d'un tag : '{ns}pubDate' -> 'pubDate'."""
    return tag.split("}")[-1] if "}" in tag else tag


def normalize_type(value, title="", default="Stage", description="") -> str:
    """Déduit le type d'annonce à partir du texte, avec repli sur la source."""
    text = f"{clean_text(value)} {clean_text(title)}".lower()
    # Les stages sont cherchés aussi dans le corps de l'annonce (« internship
    # stipend », « stage de 6 mois ») : les listings ne le répètent pas toujours
    # dans le titre. `Formation` reste sur les champs titre/catégorie seulement
    # pour éviter qu'un simple « formation requise » ne transforme un emploi.
    early = f"{text} {clean_text(description).lower()}"
    if re.search(r"\balternance\b|\bapprentissage\b|\bapprenti(e|s)?\b", early):
        return "Alternance"
    if re.search(r"\bstage\b|stagiaire|\bintern(ship)?\b|\bintern\b|\btrainee\b|immersion", early):
        return "Stage"
    if re.search(r"\bformation\b|\bcertification\b|\bbootcamp\b|stage de perfectionnement", text):
        return "Formation"
    if re.search(r"\bcdi\b|\bcdd\b|\bemploi\b|recrutement", text):
        return "Emploi"
    return default if default in ALLOWED_TYPES else "Stage"


def normalize_date(value):
    """Convertit une date (FR, EN, ISO, RFC822) en YYYY-MM-DD."""
    text = clean_text(value)
    if not text:
        return None

    try:
        return parsedate_to_datetime(text).date().isoformat()
    except (TypeError, ValueError, IndexError):
        pass

    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d/%m/%Y", "%d-%m-%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(text, fmt).date().isoformat()
        except ValueError:
            continue

    try:
        return datetime.fromisoformat(text.replace("Z", "+00:00")).date().isoformat()
    except ValueError:
        pass

    match = re.search(r"(\d{1,2})\s+([a-zéûâêîôû]+)\s+(\d{4})", text.lower())
    if match:
        day, month_word, year = match.groups()
        month = MOIS_FR.get(month_word) or MOIS_EN.get(month_word)
        if month:
            try:
                return date(int(year), month, int(day)).isoformat()
            except ValueError:
                return None
    return None


def normalize_location(value) -> str:
    text = clean_text(value)
    if not text:
        return "Remote"
    if re.search(r"télétravail|teletravail|remote|à distance|a distance", text, re.I):
        return "Remote"
    if text.lower() in {"stage", "emploi", "alternance", "apprentissage", "cdd", "cdi",
                        "mission", "vie", "job étudiant", "job etudiant"}:
        return ""
    return text[:255]


def normalize_country(*values, default="International") -> str:
    """Déduit le pays (ou la zone) depuis les champs explicites de la source."""
    for value in values:
        text = clean_text(value)
        if not text:
            continue
        text = text.casefold()
        matches = []
        for canonical, patterns in COUNTRY_ALIASES.items():
            for pattern in patterns:
                found = re.search(pattern, text)
                if found:
                    matches.append((found.start(), canonical))
        if matches:
            return min(matches, key=lambda item: item[0])[1]
    return default


def fold_text(value) -> str:
    """Comparaison insensible à la casse et aux accents (Amérique = Amerique)."""
    text = unicodedata.normalize("NFD", str(value or ""))
    return "".join(c for c in text if unicodedata.category(c) != "Mn").casefold()


def country_matches(country, wanted) -> bool:
    """Vrai si le pays appartient au filtre demandé (pays exact ou groupe)."""
    candidate = fold_text(country)
    target = fold_text(wanted)
    if candidate == target:
        return True
    for group, members in COUNTRY_GROUPS.items():
        if fold_text(group) == target and candidate in {fold_text(m) for m in members}:
            return True
    return False


def short(value, length: int) -> str:
    return clean_text(value)[:length]


# --------------------------------------------------------------------------- #
# Lecture des sources
# --------------------------------------------------------------------------- #

def sanitize_xml(text: str) -> str:
    """Convertit les entités HTML courantes en entités numériques valides en XML."""
    allowed = {"amp", "lt", "gt", "quot", "apos"}

    def replace(match):
        name = match.group(1)
        if name in allowed:
            return match.group(0)
        value = html_entities.html5.get(f"{name};")
        if value:
            return "".join(f"&#{ord(character)};" for character in value)
        return match.group(0)

    return re.sub(r"&([A-Za-z][A-Za-z0-9]*);", replace, text)


def parse_rss(xml_text: str) -> list[dict]:
    """Extrait les <item> / <entry> d'un flux RSS ou Atom."""
    root = ET.fromstring(sanitize_xml(xml_text))
    records = []
    for element in root.iter():
        if local_name(element.tag).lower() not in ("item", "entry"):
            continue
        record = {}
        for child in element:
            tag = local_name(child.tag)
            text = "".join(child.itertext()).strip()
            if tag not in record:
                record[tag] = text
            elif isinstance(record[tag], list):
                record[tag].append(text)
            else:
                record[tag] = [record[tag], text]
            for attr_name, attr_value in child.attrib.items():
                record[f"{tag}@{local_name(attr_name)}"] = attr_value
        records.append(record)
    return records


def extract_value(source_type: str, record, spec, base_url: str):
    """Extrait une valeur selon le type de source."""
    if spec is None:
        return ""
    if isinstance(spec, list):
        for candidate in spec:
            value = extract_value(source_type, record, candidate, base_url)
            if clean_text(value):
                return value
        return ""
    if source_type == "html":
        if isinstance(spec, str):
            spec = {"selector": spec, "attr": "text"}
        selector = spec.get("selector")
        if not selector:
            return ""
        if selector in ("self", ":self", "&"):
            node = record
        else:
            node = record.select_one(selector)
        if node is None:
            return ""
        attribute = spec.get("attr", "text")
        if attribute == "text":
            value = node.get_text(" ", strip=True)
        elif attribute in ("html", "inner_html"):
            value = node.decode_contents()
        else:
            value = node.get(attribute, "")
        if attribute in ("href", "src", "action") and value:
            value = urljoin(base_url, value)
        return apply_regex(value, spec)

    path = spec if isinstance(spec, str) else spec.get("path")
    value = get_path(record, path)
    if isinstance(spec, dict):
        value = apply_regex(value, spec)
    return value


def extract_values(source_type: str, record, spec, base_url: str) -> list:
    """Comme extract_value, mais garde toutes les valeurs d'une liste de champs."""
    if spec is None:
        return []
    if isinstance(spec, list):
        values = []
        for candidate in spec:
            values.extend(extract_values(source_type, record, candidate, base_url))
        return values
    value = extract_value(source_type, record, spec, base_url)
    return [value] if clean_text(value) else []


def apply_regex(value, spec):
    """Applique une regex à toute valeur extraite (RSS, JSON ou HTML)."""
    pattern = spec.get("regex") if isinstance(spec, dict) else None
    if not pattern or not value:
        return value
    found = re.search(pattern, str(value))
    if not found:
        return ""
    return found.group(1) if found.groups() else found.group(0)


def display_url(url: str, source: dict) -> str:
    """Retire un préfixe de proxy pour afficher l'URL d'origine de l'annonce."""
    prefix = source.get("source_url_prefix") or ""
    if prefix and url.startswith(prefix):
        return url[len(prefix):]
    return url


def fetchable_url(url: str, source: dict) -> str:
    """Ajoute un préfixe de proxy quand le site n'est pas joignable directement."""
    prefix = source.get("fetch_prefix") or ""
    if prefix and url and not url.startswith(prefix):
        return prefix + url
    return url


def parse_markdown_items(content: str, pattern: str) -> list[dict]:
    """Extrait les annonces d'une page markdown (ex. miroir Jina Reader)."""
    names = ["title", "link", "description", "company", "location"]
    records = []
    for line in content.splitlines():
        match = re.search(pattern, line)
        if not match:
            continue
        if match.re.groupindex:
            record = match.groupdict()
        else:
            record = {names[i]: value for i, value in enumerate(match.groups())
                      if i < len(names) and value}
        cleaned = {key: value for key, value in record.items() if value}
        if cleaned.get("title") and cleaned.get("link"):
            records.append(cleaned)
    return records


def build_offer(source: dict, record, base_url: str):
    """Transforme une annonce brute en offre structurée pour l'API Stage Up."""
    fields = source.get("fields", {})
    source_type = source.get("type", "rss")

    def field(name):
        return extract_value(source_type, record, fields.get(name), base_url)

    titre = clean_text(field("title"))
    description = clean_text(field("description"))
    if len(titre) < 4 or len(description) < 10:
        return None

    link = clean_text(field("link"))
    if link and not link.startswith(("http://", "https://")):
        link = urljoin(base_url, link)
    source_url = display_url(link or base_url, source)

    entreprise = short(field("company") or source.get("company"), 255) or "Annonce externe"
    type_brut = field("type") or source.get("category") or source.get("type_offre")
    key = hashlib.sha1(f"{source.get('name', '')}|{source_url}|{titre}".encode("utf-8")).hexdigest()[:16]

    location_brut = field("location")
    location = (normalize_location(location_brut) if clean_text(location_brut)
                else normalize_location(source.get("location")))

    # Le pays porté par l'annonce (texte, lieu, champs dédiés) prime sur le
    # pays par défaut de la source : utile pour les flux mixtes (ambassades,
    # offres internationales, pages multi-pays).
    country_values = extract_values(source_type, record, fields.get("country"), base_url)
    country_values.extend([location_brut, titre, description[:500]])
    country = normalize_country(*country_values, default="")
    if not country:
        country = normalize_country(source.get("country"), default="International")

    # Quand une offre d'un flux « France » concerne une ambassade à l'étranger,
    # le lieu par défaut ne doit pas contredire le pays détecté.
    default_location = normalize_location(source.get("location"))
    if (default_location and fold_text(location) == fold_text(default_location)
            and fold_text(country) != fold_text(default_location)):
        location = country

    return {
        "source_key": key,
        "source_name": short(source.get("name"), 255) or "Source externe",
        "source_url": source_url[:500],
        "titre": titre[:255],
        "description": description,
        "type_offre": normalize_type(type_brut, titre, source.get("category", "Stage"),
                                     description),
        "entreprise": entreprise,
        "location": location,
        "country": country,
        "sector": short(field("sector") or source.get("sector"), 100) or "Divers",
        "salary": short(field("salary"), 100),
        "duration": short(field("duration"), 100),
        "date_publication": normalize_date(field("published") or field("date")),
    }


class RobotsCache:
    """Petit cache de robots.txt par domaine."""

    def __init__(self, enabled: bool, timeout: int, user_agent: str):
        self.enabled = enabled
        self.timeout = timeout
        self.user_agent = user_agent
        self._parsers = {}

    def allowed(self, url: str) -> bool:
        if not self.enabled:
            return True
        parsed = urlparse(url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        if origin not in self._parsers:
            parser = urllib.robotparser.RobotFileParser()
            try:
                response = requests.get(
                    f"{origin}/robots.txt",
                    headers={"User-Agent": self.user_agent},
                    timeout=self.timeout,
                )
                parser.parse(response.text.splitlines() if response.ok else [])
            except requests.RequestException:
                parser.parse([])  # pas de robots.txt accessible => accès autorisé
            self._parsers[origin] = parser
        return self._parsers[origin].can_fetch(self.user_agent, url)


def fetch(url: str, settings: dict, robots: RobotsCache, respect: bool = True) -> str:
    if respect and not robots.allowed(url):
        raise PermissionError(f"robots.txt interdit l'accès à {url}")
    delay = float(settings.get("delay_between_requests", 1.0))
    if delay > 0:
        time.sleep(delay)
    response = requests.get(
        url,
        headers={"User-Agent": settings.get("user_agent", USER_AGENT),
                 "Accept-Language": "fr-FR,fr;q=0.9,en;q=0.7"},
        timeout=int(settings.get("request_timeout", 20)),
    )
    response.raise_for_status()
    return response.text


def source_urls(source: dict) -> list[dict]:
    """Accepte une URL, une liste d'URLs ou d'objets {url, country, ...}."""
    urls = source.get("urls")
    if not urls:
        urls = [source.get("url")]
    if not isinstance(urls, list):
        urls = [urls]
    result = []
    for item in urls:
        if isinstance(item, dict):
            if item.get("url"):
                result.append(item)
        elif item:
            result.append({"url": item})
    return result


def page_numbers(source: dict) -> list[int | None]:
    """Retourne les pages à parcourir : None = une seule requête sans pagination."""
    pages = source.get("pages")
    if pages is None:
        return [None]
    if isinstance(pages, int):
        return list(range(1, pages + 1))
    if isinstance(pages, dict):
        start = int(pages.get("start", 1))
        end = int(pages.get("end", start))
        step = int(pages.get("step", 1)) or 1
        return list(range(start, end + 1, step))
    if isinstance(pages, list):
        return [int(page) for page in pages]
    return [None]


def page_url(url: str, page, source: dict):
    """Construit l'URL d'une page via {page} ou le paramètre `page_param`."""
    if page is None:
        return url
    if "{page}" in url:
        return url.replace("{page}", str(page))
    param = source.get("page_param")
    if not param:
        return None
    separator = "&" if "?" in url else "?"
    return f"{url}{separator}{param}={page}"


def source_for_target(source: dict, target: dict) -> dict:
    """Applique les surcharges d'une URL (notamment `country`) à la source."""
    merged = dict(source)
    merged.update({key: value for key, value in target.items() if key != "url"})
    return merged


def html_records(content: str, source: dict) -> list:
    """Essaie plusieurs sélecteurs CSS et garde le premier qui trouve des annonces."""
    soup = BeautifulSoup(content, "html.parser")
    selectors = source.get("item_selectors")
    if not selectors:
        selectors = [source.get("item_selector", "")]
    for selector in selectors:
        if not selector:
            continue
        records = soup.select(selector)
        if records:
            return records
    return []


def enrich_from_detail(offer: dict, source: dict, settings: dict,
                       robots: RobotsCache) -> dict:
    """Récupère le corps d'une petite annonce quand le listing est trop court."""
    config = source.get("detail_page")
    if not config:
        return offer
    url = offer.get("source_url", "")
    if not url.startswith(("http://", "https://")):
        return offer

    min_length = int(config.get("min_description_length", 120))
    if len(offer.get("description", "")) >= min_length and not config.get("always", False):
        return offer

    try:
        content = fetch(fetchable_url(url, source), settings, robots,
                        source.get("respect_robots_txt", True))
    except Exception as error:  # une fiche cassée ne bloque pas le reste
        print(f"  ! Fiche détail ignorée ({url}) : {type(error).__name__} : {error}",
              file=sys.stderr)
        return offer

    if config.get("type") == "markdown":
        text = content.split("Markdown Content:", 1)[-1]
        for marker in config.get("stop_markers", ["## Offres similaires"]):
            text = text.split(marker, 1)[0]
        for pattern in config.get("drop_line_patterns",
                                  [r"^\[←.*$", r"^\[💬.*$", r"^\[📧.*$",
                                   r"^\[(Postuler|Préparer|📄).*$"]):
            text = re.sub(pattern, "", text, flags=re.MULTILINE)
        text = re.sub(r"^#{1,6}\s*", "", text, flags=re.MULTILINE)
        text = text.replace("**", "")
        text = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text)
        cleaned = clean_text(text)
        if len(cleaned) >= min_length:
            offer["description"] = cleaned[:10000]
        return offer

    soup = BeautifulSoup(content, "html.parser")
    for selector in config.get("strip_selectors", ["script", "style", "nav",
                                                  "header", "footer", "aside", "form"]):
        for node in soup.select(selector):
            node.decompose()

    best = ""
    for selector in config.get("selectors", ["article", "main", ".content",
                                             ".contenu", ".offre", "body"]):
        for node in soup.select(selector):
            text = clean_text(node.get_text(" ", strip=True))
            if len(text) > len(best):
                best = text
        if len(best) >= min_length:
            break
    if best:
        offer["description"] = best[:10000]
    return offer


def scrape_source(source: dict, settings: dict, robots: RobotsCache) -> list[dict]:
    source_type = source.get("type", "rss").lower()
    urls = source_urls(source)
    if not urls:
        print(f"  ! Source '{source.get('name')}' sans URL, ignorée.")
        return []

    max_items = int(source.get("max_items") or settings.get("max_items_per_source", 100))
    detail_config = source.get("detail_page")
    max_details = int(detail_config.get("max_pages", 250)) if detail_config else 0
    detail_count = 0
    offers = []
    fetched = set()

    for target in urls:
        effective_source = source_for_target(source, target)
        for page in page_numbers(effective_source):
            url = page_url(target["url"], page, effective_source)
            if not url or url in fetched:
                continue
            fetched.add(url)

            content = fetch(url, settings, robots,
                            effective_source.get("respect_robots_txt", True))
            if source_type == "rss":
                records = parse_rss(content)
            elif source_type == "json":
                payload = json.loads(content)
                records = get_path(payload, effective_source.get("items_path", "")) or []
                if isinstance(records, dict):
                    records = [records]
            elif source_type == "html":
                records = html_records(content, effective_source)
            elif source_type == "markdown":
                records = parse_markdown_items(
                    content,
                    effective_source.get("item_pattern",
                                         r"^\s*[-*]\s+\[([^\]]+)\]\(([^)]+)\)(.*)$"),
                )
            else:
                raise ValueError(f"Type de source inconnu : {source_type}")

            if not records and page is not None and effective_source.get("stop_when_empty", True):
                break

            for record in records[:max_items]:
                offer = build_offer(effective_source, record, url)
                if not offer:
                    continue
                if detail_config and detail_count < max_details:
                    before = offer["description"]
                    offer = enrich_from_detail(offer, effective_source, settings, robots)
                    if offer["description"] != before:
                        detail_count += 1
                offers.append(offer)

        if detail_config and detail_count >= max_details:
            print(f"  ! Limite de {max_details} fiches détail atteinte pour "
                  f"'{source.get('name')}'.")
            break

    return offers


# --------------------------------------------------------------------------- #
# Sortie et envoi
# --------------------------------------------------------------------------- #

def deduplicate(offers: list[dict]) -> list[dict]:
    seen = set()
    result = []
    for offer in offers:
        signature = offer["source_key"] or hashlib.sha1(
            f"{offer['entreprise']}|{offer['titre']}|{offer['location']}|"
            f"{offer.get('country', '')}".encode("utf-8")
        ).hexdigest()[:16]
        if signature in seen:
            continue
        seen.add(signature)
        result.append(offer)
    return result


def merge_with_previous(offers: list[dict], output_dir: Path) -> list[dict]:
    """Garde les offres déjà générées : une source indisponible ne doit pas les effacer."""
    previous_path = Path(output_dir) / "offres.json"
    if not previous_path.exists():
        return offers
    try:
        previous = json.loads(previous_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        print(f"  ! Fusion impossible avec {previous_path} : {error}", file=sys.stderr)
        return offers
    if not isinstance(previous, list):
        return offers
    # Les nouvelles offres sont en tête : deduplicate() les privilégie.
    merged = deduplicate(offers + previous)
    print(f"  -> Fusion avec {len(previous)} offre(s) déjà générée(s) : "
          f"{len(merged)} offre(s) conservée(s).")
    return merged


def save_output(offers: list[dict], output_dir: Path) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "offres.json"
    csv_path = output_dir / "offres.csv"
    json_path.write_text(json.dumps(offers, ensure_ascii=False, indent=2), encoding="utf-8")

    columns = ["source_key", "source_name", "source_url", "titre", "description",
               "type_offre", "entreprise", "location", "country", "sector", "salary",
               "duration", "date_publication"]
    with csv_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(offers)
    print(f"  -> {json_path}")
    print(f"  -> {csv_path}")


def send_to_api(offers: list[dict], api_url: str, api_key: str,
                timeout: int = 120, batch_size: int = 100) -> None:
    """Envoie les offres à l'API par lots (évite DATA_UPLOAD_MAX_MEMORY_SIZE)."""
    endpoint = api_url.rstrip("/") + "/api/offres/import/"
    totals = {"created": 0, "updated": 0, "skipped": 0}
    batches = [offers[i:i + batch_size] for i in range(0, len(offers), batch_size)]

    for index, batch in enumerate(batches, 1):
        for attempt in range(1, 4):
            try:
                response = requests.post(
                    endpoint,
                    headers={"Content-Type": "application/json", "X-Scraper-Key": api_key},
                    json={"offres": batch},
                    timeout=timeout,
                )
                if not response.ok:
                    raise RuntimeError(
                        f"HTTP {response.status_code} : {response.text[:1000]}"
                    )
                result = response.json()
                for key in totals:
                    totals[key] += int(result.get(key, 0) or 0)
                print(f"  -> Lot {index}/{len(batches)} : "
                      f"{result.get('created', 0)} créées, "
                      f"{result.get('updated', 0)} mises à jour, "
                      f"{result.get('skipped', 0)} ignorées.")
                break
            except (requests.RequestException, RuntimeError) as error:
                if attempt == 3:
                    raise RuntimeError(
                        f"Lot {index}/{len(batches)} non envoyé : {error}"
                    ) from error
                print(f"  ! {error}, nouvel essai ({attempt}/3)...")
                time.sleep(2 * attempt)

    print(f"  -> API : {totals['created']} créées, {totals['updated']} mises à jour, "
          f"{totals['skipped']} ignorées.")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Scraper d'offres Stage Up")
    parser.add_argument("--config", default=str(DEFAULT_CONFIG), help="fichier de configuration")
    parser.add_argument("--output", default=str(DEFAULT_OUTPUT), help="dossier de sortie")
    parser.add_argument("--only", action="append", help="nom(s) de source à exécuter")
    parser.add_argument("--country", action="append", help="pays ou zone à garder (ex: France, Afrique)")
    parser.add_argument("--list-sources", action="store_true", help="afficher les sources configurées")
    parser.add_argument("--list-countries", action="store_true", help="afficher les pays et zones disponibles")
    parser.add_argument("--send", action="store_true", help="envoyer les offres à l'API Stage Up")
    parser.add_argument("--send-only", action="store_true",
                        help="envoyer output/offres.json sans relancer le scraping")
    parser.add_argument("--api-url", default=None, help="ex: http://127.0.0.1:8000")
    parser.add_argument("--api-key", default=None, help="clé secrète du scraper")
    parser.add_argument("--dry-run", action="store_true", help="ne rien envoyer ni écrire")
    parser.add_argument("--replace-output", action="store_true",
                        help="remplacer offres.json au lieu de fusionner avec le passage précédent")
    args = parser.parse_args(argv)

    config_path = Path(args.config)
    if not config_path.exists():
        print(f"Configuration introuvable : {config_path}", file=sys.stderr)
        return 1
    config = json.loads(config_path.read_text(encoding="utf-8"))
    settings = config.get("settings", {})
    sources = [s for s in config.get("sources", []) if s.get("enabled", False)]

    if args.only:
        wanted = set(args.only)
        sources = [s for s in sources if s.get("name") in wanted]
        missing = wanted - {s.get("name") for s in sources}
        for name in sorted(missing):
            print(f"  ! Source '{name}' introuvable ou désactivée.")

    if args.list_sources:
        for source in config.get("sources", []):
            state = "actif" if source.get("enabled") else "désactivé"
            country = source.get("country", "International")
            urls = [target["url"] for target in source_urls(source)]
            first = urls[0] if urls else "(aucune URL)"
            print(f"- {source.get('name')} [{source.get('type')}] [{country}] : {state} — {first}")
            for extra in urls[1:]:
                print(f"    + {extra}")
        return 0

    if args.list_countries:
        print("Pays : " + ", ".join(COUNTRY_ALIASES))
        print("Zones filtrables :")
        for group, members in COUNTRY_GROUPS.items():
            print(f"- {group} : {', '.join(members)}")
        return 0

    if not sources:
        print("Aucune source active. Éditez sources.json ou utilisez --only.", file=sys.stderr)
        return 1

    if args.send_only:
        offers_path = Path(args.output) / "offres.json"
        if not offers_path.exists():
            print(f"Fichier introuvable : {offers_path}", file=sys.stderr)
            return 1
        offers = json.loads(offers_path.read_text(encoding="utf-8"))
        print(f"Envoi de {len(offers)} offre(s) depuis {offers_path}...")
        api_url = args.api_url or os.environ.get("STAGEUP_API_URL", "http://127.0.0.1:8000")
        api_key = args.api_key or os.environ.get("STAGEUP_API_KEY", "")
        if not api_key:
            print("Clé API manquante : définissez STAGEUP_API_KEY ou utilisez --api-key.",
                  file=sys.stderr)
            return 2
        send_to_api(offers, api_url, api_key)
        return 0

    robots = RobotsCache(
        enabled=bool(settings.get("respect_robots_txt", True)),
        timeout=int(settings.get("request_timeout", 20)),
        user_agent=settings.get("user_agent", USER_AGENT),
    )

    all_offers = []
    for source in sources:
        first_url = source_urls(source)
        print(f"[SOURCE] {source.get('name')} — "
              f"{first_url[0]['url'] if first_url else '(aucune URL)'}")
        try:
            offers = scrape_source(source, settings, robots)
            print(f"  {len(offers)} annonce(s) exploitable(s)")
            all_offers.extend(offers)
        except Exception as error:  # une source cassée ne bloque pas les autres
            print(f"  ! Échec : {type(error).__name__} : {error}", file=sys.stderr)

    offers = deduplicate(all_offers)
    print(f"\nTOTAL : {len(offers)} offre(s) unique(s) "
          f"(avant déduplication : {len(all_offers)}).")

    if not args.dry_run and not args.replace_output:
        offers = merge_with_previous(offers, Path(args.output))

    if args.country:
        before = len(offers)
        offers = [
            offer for offer in offers
            if any(country_matches(offer.get("country"), wanted) for wanted in args.country)
        ]
        print(f"Filtre pays {', '.join(args.country)} : {len(offers)} offre(s) retenue(s) "
              f"sur {before}.")

    if args.dry_run:
        shown = min(5, len(offers))
        print(json.dumps(offers[:5], ensure_ascii=False, indent=2))
        print(f"\nAperçu : {shown} offre(s) sur {len(offers)} (mode --dry-run).")
        return 0

    if offers:
        save_output(offers, Path(args.output))
    else:
        print("Aucune offre à enregistrer.")

    if args.send:
        api_url = args.api_url or os.environ.get("STAGEUP_API_URL", "http://127.0.0.1:8000")
        api_key = args.api_key or os.environ.get("STAGEUP_API_KEY", "")
        if not api_key:
            print("Clé API manquante : définissez STAGEUP_API_KEY ou utilisez --api-key.", file=sys.stderr)
            return 2
        send_to_api(offers, api_url, api_key)
    else:
        print("Envoi ignoré (ajoutez --send pour alimenter la plateforme).")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
