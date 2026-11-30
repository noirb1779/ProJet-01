# Scraper Stage Up

Récupère des annonces de **stage, alternance, emploi et formation** depuis des flux RSS, des API JSON, des pages HTML ou des pages markdown, les nettoie, les structure, puis les envoie à la plateforme Stage Up.

## 1. Installation

```powershell
cd D:\stage-up\scraper
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

## 2. Configurer les sources

Édite `sources.json` et mets `enabled: true` sur les sources à utiliser. Quatre formats sont supportés :

| Type | Description | Champs utiles |
|------|-------------|---------------|
| `rss` | Flux RSS / Atom | `fields` = noms des balises (`title`, `link`, `description`, `pubDate`, ...) |
| `json` | API JSON | `items_path` = chemin vers le tableau (`results`, `data.offres`, ...), `fields` = chemins avec points (`entreprise.nom`) |
| `html` | Page d'annonces | `item_selector` / `item_selectors`, `fields` = `{ "selector": "...", "attr": "text|href|datetime" }` |
| `markdown` | Page convertie en markdown | `item_pattern` (regex avec groups `title`, `link`, `description`), `fields` = chemins de clés extraites |

Champs reconnus dans `fields` : `title`, `link`, `description`, `company`, `location`,
`country`, `published`, `type`, `sector`, `salary`, `duration`.

Un champ peut être une **liste de chemins** (le premier non vide gagne), utile pour les flux TalentSoft où `<category>` est répété :

```json
"location": "category[-1]",
"type": ["category[-2]", "title"],
"country": ["title", "description"],
"sector": "category[0]"
```

Une regex peut être appliquée à n'importe quel champ (`rss`, `json`, `html`, `markdown`) :

```json
"company": { "path": "title", "regex": "^([^:]+):" },
"location": { "path": "description", "regex": "(?i)Location\\s*:?\\s*\\*?\\s*([^<*\\n]{2,120})" }
```

### Pays et régions

Chaque source peut déclarer `"country": "France"`. Ce pays sert de **repli** :
les valeurs portées par l'annonce (champ `country`, lieu, titre, description)
priment toujours sur le pays par défaut de la source. C'est indispensable pour
les flux mixtes (ambassades, pages multi-pays, télétravail).

La détection reconnaît notamment la France, les États-Unis, le Canada, le
Royaume-Uni, l'Allemagne, l'Afrique du Sud, le Kenya, le Ghana, l'Ouganda, la
Côte d'Ivoire, le Cameroun, le Maroc, Taïwan, etc. Les valeurs `International`,
`Europe`, `Afrique` et `Amérique` sont des zones regroupées, utilisables à la
fois dans `sources.json` et avec `--country`.

### Plusieurs URLs et surcharges par URL

Une source peut couvrir plusieurs pages du même site. Chaque URL peut surcharger
`country`, `location`, `category` ou tout autre champ de la source :

```json
"urls": [
  { "url": "https://jobwebkenya.com/feed/", "country": "Kenya", "location": "Kenya" },
  { "url": "https://www.jobwebghana.com/feed/", "country": "Ghana", "location": "Ghana" }
]
```

Les variantes d'une même plateforme gardent le **même `source_name`** pour que
la déduplication et l'upsert API fonctionnent correctement.

Pagination : `pages`, `page_param`, `{page}` dans l'URL, `stop_when_empty`.
Exemple : `"url": "https://exemple.fr/offres?page={page}", "pages": [1, 2, 3]`.

### Fiches détail (« petites annonces »)

Quand le listing ne contient qu'un titre et une ligne de métadonnées, la source
peut demander le téléchargement de la fiche complète :

```json
"detail_page": {
  "enabled": true,
  "always": true,
  "min_description_length": 90,
  "max_pages": 250,
  "type": "markdown",
  "selectors": ["article", "main", ".contenu", "body"],
  "strip_selectors": ["script", "style", "nav", "header", "footer", "aside", "form"],
  "stop_markers": ["## Offres similaires", "Source :"]
}
```

- HTML : `selectors` essaie les sélecteurs CSS dans l'ordre et garde le texte le plus long.
- Markdown : `stop_markers` coupe les sections « offres similaires », CTA, etc.
- `max_pages` limite le nombre de fiches téléchargées par exécution.
- `always: true` force l'enrichissement même si le listing paraît déjà long.

Pour un site injoignable, une source `markdown` peut passer par Jina Reader avec
`source_url_prefix` (affiche l'URL d'origine) et `fetch_prefix` (télécharge via le
miroir). **Une telle source est désactivée dans `sources.json`** car le
`robots.txt` de Jina interdit les robots génériques ; ne l'active que si tu
acceptes cette exception (`respect_robots_txt: false`).

### Sources réelles déjà actives dans `sources.json`

| Source | Pays / zone | Détail |
|---|---|---|
| Amundi, APAVE, Air France, Passerelles Économie | France | Flux TalentSoft (stages/emplois) |
| Fonction publique - Stages | France + ambassades | `pass.fonction-publique.gouv.fr/flux/offres_stages` |
| Jobtenir - Econocom | France | `jobtenir.com/entreprises/econocom/flux.xml` |
| YubHub | France + international | Flux France, stages/graduate par catégorie |
| Jobweb Afrique | Kenya, Ghana, Ouganda, Tanzanie, Rwanda, Zambie | 6 flux RSS |
| Emploi Rapide 24 | 18 pays/zones | Page globale + pages pays, fiches détail activées |
| We Work Remotely | USA / international | Flux programmation |
| Python.org Jobs | International | Détection de localisation dans la description |
| Job Bank Canada | Canada | Flux **Atom** (`summary`, `link@href`, `updated`) — peut être lent selon le réseau |
| ReliefWeb | Afrique / international | Désactivé : son `robots.txt` interdit `/jobs/rss.xml` |

> Job Bank Canada et Emploi Rapide 24 peuvent être bloqués ou lents selon le
> réseau local. Le scraper journalise l'échec et continue avec les autres
> sources. Mets `"enabled": false` sur une source si elle n'est pas accessible
> chez toi, ou active l'alternative Jina Reader documentée ci-dessus.

Le scraper :
- supprime le HTML et les entités, normalise les espaces ;
- convertit les dates (FR, EN, ISO, RFC822) en `AAAA-MM-JJ` ;
- détecte le type (`Stage`, `Alternance`, `Formation`, `Emploi`) depuis le titre
  **et** le corps de l'annonce (utile pour les stages en petites annonces) ;
- déduplique les annonces via `source_key` inchangé
  (`sha1(source_name|source_url|titre)`) ;
- respecte `robots.txt` et attend 1 seconde entre deux requêtes (configurable,
  et surchargeable par source).

> Vérifie toujours les conditions d'utilisation du site source avant de l'activer.

## 3. Tester sans rien modifier

```powershell
.\.venv\Scripts\python.exe scraper.py --list-sources
.\.venv\Scripts\python.exe scraper.py --list-countries
.\.venv\Scripts\python.exe scraper.py --only "Python.org Jobs" --dry-run
.\.venv\Scripts\python.exe scraper.py --country France --country Afrique --dry-run
.\.venv\Scripts\python.exe scraper.py --only "Emploi Rapide 24" --country Afrique --dry-run
```

`--dry-run` affiche un aperçu et **n'écrit aucun fichier**. Sans `--dry-run`, les
résultats sont écrits dans `output/offres.json` et `output/offres.csv`. Chaque
offre contient le champ `country`.

## 4. Alimenter la plateforme

Ajoute une clé secrète dans `D:\stage-up\backend\.env` :

```
SCRAPER_API_KEY=une-cle-longue-et-aleatoire
```

Puis redémarre le serveur Django et lance :

```powershell
$env:STAGEUP_API_URL = "http://127.0.0.1:8000"
$env:STAGEUP_API_KEY = "une-cle-longue-et-aleatoire"
.\.venv\Scripts\python.exe scraper.py --send
```

Si les offres ont déjà été générées et que tu veux seulement les pousser à l'API
(sans relancer le scraping) :

```powershell
.\.venv\Scripts\python.exe scraper.py --send-only
```

L'envoi se fait par lots de 100 offres pour rester sous la limite
`DATA_UPLOAD_MAX_MEMORY_SIZE` de Django. Chaque lot est retenté jusqu'à 3 fois ;
si un lot échoue encore, le scraper s'arrête avec une erreur contenant le corps
de la réponse de l'API — aucun lot n'est jamais ignoré silencieusement.

Les offres de plus de 7 jours passent en rouge sur le site et sont supprimées
automatiquement le 8e jour par la commande `supprimer_offres_anciennes` (voir le
README racine). Cette commande retire aussi ces offres de `output/offres.json`
et `output/offres.csv`.

Quand `output/offres.json` existe déjà, un nouveau passage **fusionne** les
résultats avec les offres précédentes (les nouvelles données priment sur les
anciennes pour une même `source_key`). Ainsi, une source temporairement
indisponible ne fait pas disparaître ses offres du fichier. Utilisez
`--replace-output` si vous voulez au contraire repartir de zéro à chaque passage.

Les offres sont visibles dans `/api/offres/public/` et sur la page React `/offres`.
Un nouvel passage met à jour les offres existantes (identifiées par `source_key`) au lieu de les dupliquer.

## 5. Automatisation (optionnel)

Planificateur de tâches Windows : créer une tâche quotidienne qui exécute :

```powershell
powershell -File D:\stage-up\demarrer.ps1   # lance l'API Django et le site React
D:\stage-up\scraper\.venv\Scripts\python.exe D:\stage-up\scraper\scraper.py --send
```
