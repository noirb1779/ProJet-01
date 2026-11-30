import { useEffect } from 'react';
import { Link } from 'react-router-dom';

const STRUCTURE = [
  {
    icon: 'fa-user',
    title: 'En-tête',
    text: 'Nom et prénom bien visibles, puis une adresse email sérieuse, un téléphone avec indicatif, votre ville/pays et un lien LinkedIn ou GitHub. Inutile d’indiquer votre adresse complète, votre âge ou votre situation familiale.',
    example: 'AMINA DIALLO · amina.diallo@email.com · +221 77 000 00 00 · Dakar, Sénégal',
  },
  {
    icon: 'fa-bullseye',
    title: 'Titre du profil',
    text: 'Une seule ligne qui annonce votre cible, par exemple « Étudiante en informatique — recherche stage data ». Reprenez l’intitulé de l’offre seulement s’il correspond réellement à votre parcours.',
    example: 'ÉTUDIANTE EN INFORMATIQUE — STAGE DATA ANALYST',
  },
  {
    icon: 'fa-graduation-cap',
    title: 'Formation',
    text: 'Diplôme visé ou obtenu, établissement, ville et dates au format mois/année. Quand vous êtes étudiant, cette partie vient avant les expériences. Ajoutez les modules directement utiles à l’offre.',
    example: '2024 – 2026 | Licence informatique, Université Cheikh Anta Diop, Dakar',
  },
  {
    icon: 'fa-briefcase',
    title: 'Expériences',
    text: 'Du plus récent au plus ancien : intitulé, entreprise, dates, puis 2 à 4 puces courtes. Commencez chaque puce par un verbe d’action et terminez par un résultat chiffré quand c’est possible. Un stage, un job étudiant ou un projet de cours compte.',
    example: 'Stage — Service data, Société X · 06/2025 – 08/2025\n• Nettoyage de 12 000 lignes de données clients\n• Création d’un tableau de bord utilisé par 4 équipes',
  },
  {
    icon: 'fa-cogs',
    title: 'Compétences',
    text: 'Regroupez par famille : langages et outils, langues, compétences humaines. Ne gardez que celles que vous pouvez défendre en entretien. Pour les langues, utilisez un niveau clair (Débutant, Intermédiaire, Courant, Maternel).',
    example: 'Python, SQL, Excel · Français : courant · Anglais : intermédiaire (B1)',
  },
  {
    icon: 'fa-lightbulb',
    title: 'Projets et centres d’intérêt',
    text: 'Ajoutez au maximum deux projets avec un lien vers le dépôt ou la démo. Les centres d’intérêt tiennent en une ligne et n’ont d’intérêt que s’ils appuient votre candidature.',
    example: 'Application de suivi de stage — github.com/amina/suivi-stage',
  },
];

const FORMATTING = [
  {
    title: 'Une page, pas un dossier',
    text: 'Une page suffit pour un étudiant ou un jeune diplômé. Deux pages maximum seulement si vous avez déjà plusieurs années d’expérience pertinente.',
  },
  {
    title: 'Une lecture facile',
    text: 'Police classique (Arial, Calibri, Helvetica) entre 10 et 12 pt, titres à 14-16 pt. Restez sur une seule colonne avec des marges d’environ 2 cm : pas de tableau, de colonnes serrées ou de texte intégré dans une image.',
  },
  {
    title: 'Photo et couleurs',
    text: 'La photo n’est pas obligatoire et peut influencer la lecture : préférez un CV sans photo. Si vous en mettez une, choisissez un portrait net et neutre. Les accents colorés restent discrets (bleu, gris, bleu-vert) et ne gênent pas la lisibilité.',
  },
  {
    title: 'Le bon fichier',
    text: 'Exportez en PDF et nommez-le « Prenom_Nom_CV.pdf ». Ouvrez le fichier final pour vérifier que le texte est bien sélectionnable et que rien n’est coupé à l’impression.',
  },
];

const ATS = [
  'Lisez l’annonce et notez 5 à 8 mots-clés (outils, méthodes, diplôme, type de contrat). Intégrez ceux qui correspondent vraiment à votre profil dans le titre, les expériences ou les compétences.',
  'Gardez des intitulés simples : « Stage data analyst » plutôt qu’une formule originale que les logiciels ne reconnaîtront pas.',
  'Utilisez des Dates au format « 06/2025 – 08/2025 » ou « Juin 2025 – Août 2025 », de façon identique partout, sans trou inexpliqué.',
  'Un seul fichier suffit : n’ajoutez pas de lien vers une version Word ou une archive, sauf si l’offre le demande explicitement.',
  'Faites relire par une autre personne : elle doit retrouver en 20 secondes votre cible, votre formation et votre dernière expérience.',
];

const MISTAKES = [
  'Les fautes d’orthographe et les noms d’entreprise mal écrits.',
  'Un CV trop long, avec des paragraphes denses ou une police minuscule sur mobile.',
  'Une coordonnée périmée : l’email ou le numéro doit être celui que vous consultez vraiment.',
  'Des compétences inventées ou un diplôme exagéré : cela se vérifie toujours en entretien.',
  'Le même CV envoyé partout, sans reprendre l’intitulé ni les mots-clés de l’offre.',
  'Des informations inutiles : photo de vacances, situation familiale, opinions personnelles.',
];

const CHECKLIST = [
  'Coordonnées et lien professionnel à jour',
  'Titre adapté à l’offre visée',
  'Formation et expériences dans le bon ordre',
  'Dates cohérentes, sans ambiguïté',
  'Résultats concrets dans chaque expérience',
  'Mots-clés de l’annonce présents',
  'PDF texte sélectionnable, nommé Prenom_Nom_CV.pdf',
  'Relu par vous-même et par une autre personne',
];

export default function CvConforme() {
  useEffect(() => {
    document.title = 'Faire un CV conforme - Stage Up';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  return (
    <section className="cv-page">
      <div className="cv-container">
        <header className="cv-hero reveal">
          <span className="cv-kicker">
            <i className="fas fa-file-alt" aria-hidden="true" /> Guide pratique
          </span>
          <h1>Comment faire un CV conforme ?</h1>
          <p className="cv-lead">
            Un CV conforme n’est pas un CV « parfait » : c’est un CV qu’un recruteur
            comprend en quelques secondes et qu’un logiciel de tri peut lire. Voici
            la méthode complète, étape par étape, pour préparer le vôtre et postuler
            sereinement sur Stage Up.
          </p>
          <div className="cv-hero-actions">
            <Link to="/offres" className="btn btn-primary">
              Explorer les offres <i className="fas fa-arrow-right" aria-hidden="true" />
            </Link>
            <Link to="/" className="btn btn-secondary">
              Retour à l’accueil
            </Link>
          </div>
        </header>

        <div className="cv-summary reveal">
          <div className="cv-summary-item">
            <i className="fas fa-eye" aria-hidden="true" />
            <strong>Clair</strong>
            <span>Une information essentielle par ligne.</span>
          </div>
          <div className="cv-summary-item">
            <i className="fas fa-file-alt" aria-hidden="true" />
            <strong>Court</strong>
            <span>Une page pour un étudiant.</span>
          </div>
          <div className="cv-summary-item">
            <i className="fas fa-search" aria-hidden="true" />
            <strong>Ciblé</strong>
            <span>Les mots de l’offre, sans invention.</span>
          </div>
        </div>

        <section className="cv-block cv-catalogue cv-cat-blue reveal">
          <div className="cv-block-heading">
            <span className="cv-step">01</span>
            <div>
              <h2>La structure à respecter</h2>
              <p>
                Dans cet ordre, le lecteur trouve d’abord qui vous êtes, ce que vous
                visez, puis vos preuves. Gardez le même ordre pour toutes vos candidatures.
              </p>
            </div>
          </div>
          <div className="cv-structure-grid">
            {STRUCTURE.map((item) => (
              <article className="cv-card" key={item.title}>
                <div className="cv-card-top">
                  <span className="cv-card-icon">
                    <i className={`fas ${item.icon}`} aria-hidden="true" />
                  </span>
                  <h3>{item.title}</h3>
                </div>
                <p>{item.text}</p>
                {item.example && <pre className="cv-example">{item.example}</pre>}
              </article>
            ))}
          </div>
        </section>

        <section className="cv-block cv-catalogue cv-cat-teal reveal">
          <div className="cv-block-heading">
            <span className="cv-step">02</span>
            <div>
              <h2>La mise en forme</h2>
              <p>
                Le fond compte autant que le contenu : un CV propre donne envie de
                poursuivre la lecture, quel que soit le support utilisé.
              </p>
            </div>
          </div>
          <div className="cv-two-columns">
            {FORMATTING.map((item) => (
              <article className="cv-mini-card" key={item.title}>
                <i className="fas fa-check-circle" aria-hidden="true" />
                <div>
                  <h3>{item.title}</h3>
                  <p>{item.text}</p>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="cv-block cv-block-alt cv-catalogue cv-cat-violet reveal">
          <div className="cv-block-heading">
            <span className="cv-step">03</span>
            <div>
              <h2>Adapter le CV à chaque offre</h2>
              <p>
                Les entreprises utilisent souvent un logiciel qui recherche des mots
                précis. Quelques minutes d’ajustement peuvent faire la différence.
              </p>
            </div>
          </div>
          <ol className="cv-numbered-list">
            {ATS.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ol>
          <div className="cv-tip">
            <i className="fas fa-info-circle" aria-hidden="true" />
            <p>
              Exemple : si l’annonce demande « Excel avancé » et « anglais B2 », ces
              deux expressions doivent apparaître dans votre CV — à condition d’être
              vraies. N’ajoutez pas un mot-clé seulement pour passer un filtre.
            </p>
          </div>
        </section>

        <section className="cv-block cv-catalogue cv-cat-amber reveal">
          <div className="cv-block-heading">
            <span className="cv-step">04</span>
            <div>
              <h2>Les erreurs à éviter</h2>
              <p>Ces points sont fréquents et faciles à corriger avant l’envoi.</p>
            </div>
          </div>
          <ul className="cv-mistakes">
            {MISTAKES.map((item) => (
              <li key={item}>
                <i className="fas fa-times-circle" aria-hidden="true" /> {item}
              </li>
            ))}
          </ul>
        </section>

        <section className="cv-block cv-catalogue cv-cat-plum reveal">
          <div className="cv-block-heading">
            <span className="cv-step">05</span>
            <div>
              <h2>La checklist avant d’envoyer</h2>
              <p>Cochez chaque point, puis exportez votre CV en PDF.</p>
            </div>
          </div>
          <ul className="cv-checklist">
            {CHECKLIST.map((item) => (
              <li key={item}>
                <i className="fas fa-check-square" aria-hidden="true" /> {item}
              </li>
            ))}
          </ul>
        </section>

        <section className="cv-block cv-catalogue cv-cat-slate reveal">
          <div className="cv-block-heading">
            <span className="cv-step">06</span>
            <div>
              <h2>Un exemple de structure</h2>
              <p>Reprenez ce squelette et remplacez chaque ligne par vos informations.</p>
            </div>
          </div>
          <pre className="cv-sample">{`PRÉNOM NOM
email@exemple.com · +221 77 000 00 00 · Dakar, Sénégal · linkedin.com/in/mon-profil

ÉTUDIAN( E ) EN INFORMATIQUE — STAGE DATA ANALYST

FORMATION
2024 – 2026 | Licence informatique, Université X, Dakar
Modules : bases de données, statistiques, Python

EXPÉRIENCE
Stage data — Société X · 06/2025 – 08/2025
• Nettoyage de 12 000 lignes de données clients
• Création d’un tableau de bord consulté par 4 équipes

COMPÉTENCES
Python, SQL, Excel · Français courant · Anglais intermédiaire (B1)

PROJET
Suivi de candidatures — github.com/mon-profil/suivi`}</pre>
        </section>

        <div className="cv-bottom-cta reveal">
          <div>
            <h2>Prêt à postuler ?</h2>
            <p>
              Appliquez cette méthode, puis trouvez une offre qui correspond à votre
              profil. Les annonces importées affichent leur source et leur date de
              publication.
            </p>
          </div>
          <div className="cv-bottom-actions">
            <Link to="/offres" className="btn btn-primary">
              Voir les offres <i className="fas fa-arrow-right" aria-hidden="true" />
            </Link>
            <Link to="/coach" className="cv-back-link">
              <i className="fas fa-hands-helping" aria-hidden="true" /> Solliciter un coach
            </Link>
          </div>
        </div>
      </div>
    </section>
  );
}
