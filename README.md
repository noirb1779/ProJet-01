# Stage Up

Application de mise en relation entre étudiants et entreprises.

- **Backend** : Django 5.2 + Django REST Framework (`backend/`)
- **Frontend** : SPA React 18 + Vite + React Router (`frontend-react/`)
- **Ancien frontend statique** : retiré du projet, archivé dans `D:\stage-up-frontend-backup-20261120`

## Lancement (commandes normales)

### 1. Backend Django

```powershell
cd D:\stage-up\backend
.\.venv\Scripts\python.exe manage.py runserver 127.0.0.1:8000
```

Si l'environnement virtuel n'existe pas encore :

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
```

L'API est alors disponible sur **http://127.0.0.1:8000/api/**.

### 2. Frontend React

Dans un **second terminal** :

```powershell
cd D:\stage-up\frontend-react
npm install          # une seule fois
npm run dev
```

Le site est alors disponible sur **http://127.0.0.1:5173**.

Le serveur Vite proxifie `/api` vers Django (`127.0.0.1:8000`) : le frontend appelle
donc simplement `/api/posts/`, `/api/offres/public/`, etc., sans URL absolue ni CORS.

### 3. Arrêt

`Ctrl+C` dans chaque terminal, ou pour tout arrêter d'un coup (y compris les processus orphelins) :

```powershell
powershell -File D:\stage-up\arreter.ps1
```

`demarrer.ps1` appelle automatiquement ce script avant de relancer Django et React.

## Commandes utiles

| Action | Commande |
|---|---|
| Build de production React | `npm run build` (dans `frontend-react/`) |
| Aperçu du build | `npm run preview` |
| Tests Django | `.\.venv\Scripts\python.exe manage.py test api` |
| Créer un superuser | `.\.venv\Scripts\python.exe manage.py createsuperuser` |
| Scraper multi-pays | `D:\stage-up\scraper\.venv\Scripts\python.exe D:\stage-up\scraper\scraper.py --send` |
| Pousser les offres déjà générées | `D:\stage-up\scraper\.venv\Scripts\python.exe D:\stage-up\scraper\scraper.py --send-only` |
| Scraper en remplaçant le fichier précédent | `D:\stage-up\scraper\.venv\Scripts\python.exe D:\stage-up\scraper\scraper.py --replace-output --send` |
| Voir les pays configurés | `D:\stage-up\scraper\.venv\Scripts\python.exe D:\stage-up\scraper\scraper.py --list-countries` |

## Routes React

| Route | Page |
|---|---|
| `/` | Accueil |
| `/entreprises` | Annuaire des entreprises |
| `/offres` | Offres de stage / emploi |
| `/communaute` | Posts et commentaires (rendu structuré + pièces jointes) |
| `/connexion` | Connexion (redirection via `?redirect_url=`) |
| `/inscription` | Inscription étudiant |
| `/merci` | Confirmation |

## Offres multi-pays

Le scraper (`scraper/`) alimente la plateforme avec des offres de France, des
États-Unis, du Canada, d'Afrique et d'autres pays. Chaque offre importée possède
un champ `country` (pays exact ou zone : `International`, `Europe`, `Afrique`,
`Amérique`), visible et filtrable sur la page `/offres`.

Sur `/offres` et sur l'accueil, la carte entière est colorée selon l'ancienneté :
**vert** pour une nouvelle arrivée (publiée ou ajoutée il y a moins de 7 jours),
**rouge** dès 7 jours révolus. Un badge « Nouvelle » / « Ancienne » et une légende
accompagnent la couleur, y compris dans la fiche détaillée. La page `/offres`
affiche **12 offres par page** avec une pagination en bas (précédent, suivant,
numéros de page) ; le compteur total reste indiqué dans la barre de recherche.
Les offres sont alternées par type et par source pour éviter des pages entières
d'annonces similaires. Chaque carte importée affiche le **logo de sa source**
(favicon du domaine) avec repli sur des initiales colorées si le favicon est
indisponible ; le logo apparaît aussi dans la fiche détaillée et sur l'accueil.

La FAQ de l'accueil inclut « Comment faire un CV conforme ? » avec un lien vers
`/cv-conforme`, une page dédiée qui détaille la structure du CV, la mise en forme,
l'adaptation aux mots-clés de l'offre, les erreurs à éviter et une checklist avant
envoi. Chaque catalogue du guide possède sa teinte sombre distinctive (bleu nuit,
turquoise nuit, violet nuit, ambre nuit, prune, ardoise), appliquée au cadre, au
numéro de section et aux éléments qu'elle contient. Au scroll, le liseré de chaque
catalogue se trace, un reflet coloré le balaie une fois et les cartes montent en
cascade ; l'animation est désactivée quand le système demande « réduire les
mouvements ».

La page `/coach` permet à tout visiteur de **solliciter un coach** (CV, orientation,
recherche d'offres, entretien). Les demandes sont enregistrées via
`POST /api/coach/` et consultables dans l'administration Django (`DemandeCoach`).
Les étudiants connectés voient leurs coordonnées pré-remplies ; le formulaire reste
ouvert aux visiteurs anonymes. Chaque accompagnement (CV, orientation, offres,
entretien) possède sa couleur distinctive : elle est appliquée aux cartes, aux
étapes et au formulaire dès qu'un besoin est choisi.

Les offres rouges sont retirées automatiquement **le 8e jour** (commande Django
`supprimer_offres_anciennes`, appelée au démarrage par `demarrer.ps1`). Pour le
nettoyage quotidien même sans redémarrage, installer la tâche Windows :

```powershell
powershell -File D:\stage-up\nettoyage_offres.ps1 -Install -Heure 03:00
```

Un simple passage manuel (ou une simulation) :

```powershell
powershell -File D:\stage-up\nettoyage_offres.ps1 -Simulation
powershell -File D:\stage-up\nettoyage_offres.ps1
```

Par défaut seules les offres importées par le scraper sont supprimées ; ajoutez
`-Toutes` pour inclure les offres créées depuis le site. Les fichiers
`scraper/output/offres.json` et `offres.csv` sont nettoyés en même temps que la
base, afin qu'un prochain `--send-only` ne réimporte pas les offres supprimées.

Les sources France/Afrique sont approfondies jusqu'aux **petites annonces** :
Fonction publique - Stages, Jobtenir, YubHub (France + stages/graduate), six flux
Jobweb Afrique (Kenya, Ghana, Ouganda, Tanzanie, Rwanda, Zambie) et les 18 pages
pays d'Emploi Rapide 24. Les listings courts sont enrichis via la fiche détail
(`detail_page`) pour récupérer missions, profil et modalités de candidature.

Sources et commandes : voir `scraper/README.md`. Pour ne récupérer que certains
pays : `--country France --country Afrique` (ou `--country Canada`).

## Alertes d'offres par email

Les étudiants peuvent créer des alertes via l'API (ou plus tard depuis le tableau de bord) :

| Endpoint | Auth | Description |
|---|---|---|
| `GET /api/alertes/` | Bearer étudiant | Liste ses alertes |
| `POST /api/alertes/` | Bearer étudiant | Crée une alerte |
| `GET, PATCH, DELETE /api/alertes/<id>/` | Bearer étudiant | Détail, édition, suppression |

Critères : `nom`, `email`, `mots_cles` (séparés par des virgules), `type_offre`,
`secteur`, `lieu`, `est_active`.

Le flux est le suivant : `POST /api/offres/import/` (scraper) → nouvelles offres
→ `api/services/alert_matching.py` (comparaison) → `api/services/alert_email.py`
(récapitulatif texte + HTML) → `api/services/alert_dispatcher.py` (déduplication
via `AlerteEnvoi` et envoi après commit). Une panne email ne casse jamais l'import.

Variables `.env` (backend) :

```env
SENDGRID_API_KEY=SG.xxxx
ALERTE_EMAIL_FROM=noreply@stageup.com
ALERTE_EMAIL_SUBJECT_PREFIX=[Stage Up]
ALERTE_EMAIL_MAX_OFFRES=10
ALERTE_MIN_INTERVAL_MINUTES=0
ALERTE_NOTIFY_ON_IMPORT=True
ALERTE_EMAIL_ENABLED=True
FRONTEND_URL=http://127.0.0.1:5173
```

SendGrid est utilisé via SMTP (`smtp.sendgrid.net`,user `apikey`, mot de passe =
`SENDGRID_API_KEY`). Pour un autre fournisseur, définissez `EMAIL_BACKEND` et les
variables `EMAIL_*` classiques dans `.env`. En développement, utilisez
`EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend` pour voir les emails
dans le terminal.

Distribution manuelle / planifiable :

```powershell
.\.venv\Scripts\python.exe manage.py envoyer_alertes --jours 7 --limite 200
```

## Moteur de rendu des contenus

`backend/api/render.py` structure chaque post/commentaire en :

```json
{
  "auteur": "Alice",
  "horodatage": "2026-11-19T10:30:00Z",
  "corps_du_message": "Texte propre, sans HTML",
  "urls": ["https://exemple.com"],
  "multimedia": [
    { "type": "image", "url": "https://…", "description": "…", "source": "bbcode" }
  ]
}
```

Le filtre supprime tout code exécutable (balises `<script>`, `onerror`,
protocoles `javascript:` / `data:`). Ce JSON est exposé via le champ `rendu`
des endpoints `/api/posts/` et `/api/…/commentaires/`, et exploité par la
page React `Communaute`.
