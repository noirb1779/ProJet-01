import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import SourceLogo from '../components/SourceLogo.jsx';
import { api } from '../lib/api.js';
import { useAccess } from '../lib/access.js';
import { getOfferFreshness, freshnessLabel } from '../lib/offerUtils.js';

const STEPS = [
  {
    icon: 'fa-user-plus',
    title: 'Créez votre profil',
    description:
      'Renseignez vos compétences et vos préférences en quelques minutes, gratuitement.',
  },
  {
    icon: 'fa-bell',
    title: 'Recevez des alertes',
    description:
      'Dès qu’une offre correspond à votre profil, vous êtes prévenu par email.',
  },
  {
    icon: 'fa-paper-plane',
    title: 'Postulez sereinement',
    description:
      'Consultez le détail de l’annonce et envoyez votre candidature en un seul clic.',
  },
];

const FAQ_ITEMS = [
  {
    question: 'L’inscription est-elle gratuite ?',
    answer:
      'Oui. Créer un compte étudiant est gratuit et donne accès à toutes les offres publiques, aux alertes par email et à la communauté.',
  },
  {
    question: 'Comment fonctionnent les alertes d’offres ?',
    answer:
      'Indiquez un mot-clé, un type de contrat et une localisation. Nous comparons vos critères aux nouvelles offres et vous envoyons un récapitulatif par email dès qu’il y a une correspondance.',
  },
  {
    question: 'Comment postuler à une offre ?',
    answer:
      'Cliquez sur une offre pour afficher sa description complète. Lorsque l’annonce provient d’un site partenaire, un lien vous mène directement à l’annonce originale pour candidater.',
  },
  {
    question: 'Comment faire un CV conforme ?',
    answer:
      'Un CV conforme est clair, court et adapté à l’offre : une page pour un étudiant, des coordonnées à jour, des dates cohérentes et les mots-clés de l’annonce. Voici la méthode complète, étape par étape.',
    link: { text: 'Lire le guide détaillé', to: '/cv-conforme' },
  },
];

const formatCount = (value) => new Intl.NumberFormat('fr-FR').format(Number(value) || 0);

function externalImage(url) {
  return typeof url === 'string' && /^https?:\/\//i.test(url.trim()) ? url.trim() : null;
}

export default function Accueil() {
  const navigate = useNavigate();
  const { isAuthenticated, isStudent, loginUrl } = useAccess();

  const [offers, setOffers] = useState([]);
  const [offersLoading, setOffersLoading] = useState(true);
  const [companies, setCompanies] = useState([]);
  const [stats, setStats] = useState(null);
  const [alertKeyword, setAlertKeyword] = useState('');
  const [alertCount, setAlertCount] = useState(0);
  const [alertState, setAlertState] = useState('idle');
  const [alertMessage, setAlertMessage] = useState('');
  const [openFaq, setOpenFaq] = useState(null);

  useEffect(() => {
    document.title = 'Stage Up - Trouvez le stage de vos rêves';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  useEffect(() => {
    let alive = true;
    api
      .get('/offres/public/')
      .then((data) => {
        if (alive) setOffers(Array.isArray(data) ? data : []);
      })
      .catch(() => {
        if (alive) setOffers([]);
      })
      .finally(() => {
        if (alive) setOffersLoading(false);
      });

    api
      .get('/entreprises/')
      .then((data) => {
        if (alive) setCompanies(Array.isArray(data) ? data.slice(0, 3) : []);
      })
      .catch(() => {});

    api
      .get('/stats/')
      .then((data) => {
        if (alive) setStats(data);
      })
      .catch(() => {});

    return () => {
      alive = false;
    };
  }, []);

  useEffect(() => {
    if (!isStudent) return undefined;
    let alive = true;
    api
      .get('/alertes/')
      .then((data) => {
        if (alive) {
          setAlertCount(
            (Array.isArray(data) ? data : []).filter((alerte) => alerte.est_active).length,
          );
        }
      })
      .catch(() => {});
    return () => {
      alive = false;
    };
  }, [isStudent]);

  const featured = offers.slice(0, 3);

  const sectors = useMemo(() => {
    const counts = new Map();
    offers.forEach((offer) => {
      const name = String(offer.sector || '').trim();
      if (!name) return;
      counts.set(name, (counts.get(name) || 0) + 1);
    });
    return [...counts.entries()]
      .sort((a, b) => b[1] - a[1] || a[0].localeCompare(b[0]))
      .slice(0, 6)
      .map(([name, count]) => ({ name, count }));
  }, [offers]);

  const openOffer = (offer) => {
    navigate(`/offres?q=${encodeURIComponent(offer.title)}`);
  };

  const handleCreateAlert = async (event) => {
    event.preventDefault();
    const keyword = alertKeyword.trim();
    setAlertState('saving');
    setAlertMessage('');
    try {
      await api.post('/alertes/', {
        nom: keyword ? `Alerte ${keyword}` : 'Toutes les offres',
        mots_cles: keyword,
      });
      setAlertCount((count) => count + 1);
      setAlertKeyword('');
      setAlertState('success');
      setAlertMessage('Alerte activée ! Vous recevrez un récapitulatif par email.');
    } catch (error) {
      setAlertState('error');
      setAlertMessage(error?.message || "Impossible d'activer l'alerte pour le moment.");
    }
  };

  return (
    <>
      <section className="hero-section">
        <div className="hero-container">
          <div className="hero-text">
            <h1 className="hero-title">
              Trouvez le <span className="accent-primary">stage de vos rêves</span>
            </h1>
            <p className="hero-subtitle">
              Connectez-vous avec les meilleures entreprises africaines et lancez une carrière
              pleine d'impact.
            </p>
            <div className="hero-cta">
              <Link to="/offres" className="btn btn-primary">
                Explorer les offres <i className="fas fa-arrow-right" />
              </Link>
              {!isAuthenticated && (
                <Link to="/inscription" className="btn btn-secondary">
                  Créer un compte
                </Link>
              )}
            </div>
          </div>

          <div className="hero-visual">
            <div className="visual-container">
              <div className="floating-circle circle-1" />
              <div className="floating-circle circle-2" />
              <div className="floating-circle circle-3" />
              <img
                className="hero-image"
                src="/Assets/emmanuel-ikwuegbu-h5xEHzfepNk-unsplash.jpg"
                alt="Jeune professionnel au travail"
              />
            </div>
          </div>
        </div>
      </section>

      <section className="featured-section">
        <div className="content-container">
          <div className="section-header reveal">
            <span className="section-kicker">Fraîchement publiées</span>
            <h2 className="section-title">Offres à la une</h2>
            <p className="section-subtitle">
              Un aperçu des opportunités qui viennent d'arriver sur Stage Up.
            </p>
            <Link to="/offres" className="section-link">
              Explorer toutes les offres <i className="fas fa-arrow-right" />
            </Link>
          </div>

          <div className="featured-grid">
            {offersLoading &&
              [0, 1, 2].map((index) => (
                <div className="featured-card is-skeleton" key={`skeleton-${index}`} aria-hidden="true">
                  <span className="skeleton-line skeleton-line-sm" />
                  <span className="skeleton-line skeleton-line-lg" />
                  <span className="skeleton-line" />
                  <span className="skeleton-line skeleton-line-sm" />
                </div>
              ))}

            {!offersLoading && featured.length === 0 && (
              <p className="featured-empty">
                Aucune offre pour le moment. Revenez bientôt — de nouvelles opportunités
                arrivent régulièrement.
              </p>
            )}

            {featured.map((offer, index) => (
              <div
                className={`featured-card reveal is-${getOfferFreshness(offer)}`}
                role="button"
                tabIndex={0}
                aria-label={`Voir le détail de ${offer.title}`}
                key={offer.id}
                style={{ '--stagger': index }}
                onClick={() => openOffer(offer)}
                onKeyDown={(event) => {
                  if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) {
                    event.preventDefault();
                    openOffer(offer);
                  }
                }}
              >
                <span className="featured-card-top">
                  <span className={`featured-type badge-${String(offer.type || 'offre').toLowerCase()}`}>
                    <i className="fas fa-briefcase" /> {offer.type || 'Offre'}
                  </span>
                  {offer.is_scraped && (
                    <SourceLogo
                      sourceName={offer.source_name}
                      sourceUrl={offer.source_url}
                      size={22}
                    />
                  )}
                  {offer.is_scraped && <span className="featured-badge">Importée</span>}
                  <span className={`freshness-badge is-${getOfferFreshness(offer)}`}>
                    <i
                      className={`fas ${
                        getOfferFreshness(offer) === 'new' ? 'fa-star' : 'fa-clock'
                      }`}
                      aria-hidden="true"
                    />
                    {freshnessLabel(getOfferFreshness(offer))}
                  </span>
                </span>
                <h3>{offer.title}</h3>
                <span className="featured-company">
                  <i className="fas fa-building" /> {offer.company}
                </span>
                <span className="featured-resume">
                  {offer.resume || offer.description || 'Description non disponible'}
                </span>
                <span className="featured-card-footer">
                  <span>
                    <i className="fas fa-map-marker-alt" /> {offer.location || 'À distance'}
                  </span>
                  <span className="featured-card-link">
                    Voir l'offre <i className="fas fa-arrow-right" />
                  </span>
                </span>
              </div>
            ))}
          </div>

          {sectors.length > 0 && (
            <div className="sector-strip reveal">
              <h3>Explorer par secteur</h3>
              <div className="sector-chips">
                {sectors.map((sector) => (
                  <Link
                    key={sector.name}
                    to={`/offres?secteur=${encodeURIComponent(sector.name)}`}
                    className="sector-chip"
                  >
                    {sector.name} <span>{sector.count}</span>
                  </Link>
                ))}
              </div>
            </div>
          )}
        </div>
      </section>

      {stats && (
        <section className="stats-section">
          <div className="content-container">
            <div className="stats-grid reveal">
              <div className="stat-item">
                <i className="fas fa-briefcase" />
                <strong>{formatCount(stats.offres)}</strong>
                <span>Offres publiées</span>
              </div>
              <div className="stat-item">
                <i className="fas fa-building" />
                <strong>{formatCount(stats.entreprises)}</strong>
                <span>Entreprises partenaires</span>
              </div>
              <div className="stat-item">
                <i className="fas fa-users" />
                <strong>{formatCount(stats.membres)}</strong>
                <span>Membres inscrits</span>
              </div>
            </div>
          </div>
        </section>
      )}

      {companies.length > 0 && (
        <section className="partners-section">
          <div className="content-container">
            <div className="section-header reveal">
              <span className="section-kicker">Ils recrutent sur Stage Up</span>
              <h2 className="section-title">Entreprises à découvrir</h2>
              <p className="section-subtitle">Des équipes qui font confiance à la plateforme.</p>
              <Link to="/entreprises" className="section-link">
                Voir toutes les entreprises <i className="fas fa-arrow-right" />
              </Link>
            </div>

            <div className="partners-grid">
              {companies.map((company, index) => {
                const logo = externalImage(company.logo_url);
                return (
                  <Link
                    to="/entreprises"
                    className="partner-card reveal"
                    key={company.id}
                    style={{ '--stagger': index }}
                  >
                    {logo ? (
                      <img className="partner-logo" src={logo} alt="" />
                    ) : (
                      <span className="partner-initial" aria-hidden="true">
                        {String(company.company || '?').charAt(0).toUpperCase()}
                      </span>
                    )}
                    <span className="partner-info">
                      <strong>{company.company}</strong>
                      <small>{company.industry || 'Entreprise partenaire'}</small>
                    </span>
                    <i className="fas fa-arrow-up-right-from-square" aria-hidden="true" />
                  </Link>
                );
              })}
            </div>
          </div>
        </section>
      )}

      <section className="how-section">
        <div className="content-container">
          <div className="section-header reveal">
            <span className="section-kicker">Simple et rapide</span>
            <h2 className="section-title">Comment ça marche ?</h2>
            <p className="section-subtitle">
              Trois étapes pour passer de la recherche à la candidature.
            </p>
          </div>

          <div className="steps-grid">
            {STEPS.map((step, index) => (
              <article
                className="feature-step reveal"
                key={step.title}
                style={{ '--stagger': index }}
              >
                <span className="feature-step-number">0{index + 1}</span>
                <span className="feature-step-icon">
                  <i className={`fas ${step.icon}`} />
                </span>
                <h3>{step.title}</h3>
                <p>{step.description}</p>
              </article>
            ))}
          </div>
        </div>
      </section>

      <section className="faq-section">
        <div className="content-container">
          <div className="section-header reveal">
            <span className="section-kicker">Questions fréquentes</span>
            <h2 className="section-title">Vous vous demandez peut-être…</h2>
            <p className="section-subtitle">Les réponses aux questions les plus courantes.</p>
          </div>

          <div className="faq-list reveal">
            {FAQ_ITEMS.map((item, index) => (
              <div className={`faq-item${openFaq === index ? ' is-open' : ''}`} key={item.question}>
                <button
                  type="button"
                  className="faq-question"
                  aria-expanded={openFaq === index}
                  aria-controls={`faq-answer-${index}`}
                  onClick={() => setOpenFaq(openFaq === index ? null : index)}
                >
                  <span>{item.question}</span>
                  <i className="fas fa-plus" aria-hidden="true" />
                </button>
                <div className="faq-answer-wrap" id={`faq-answer-${index}`}>
                  <p>
                    {item.answer}{' '}
                    {item.link && (
                      <Link className="faq-answer-link" to={item.link.to}>
                        {item.link.text}{' '}
                        <i className="fas fa-arrow-right" aria-hidden="true" />
                      </Link>
                    )}
                  </p>
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      <section className="alert-cta-section">
        <div className="content-container">
          <div className="alert-cta-container reveal">
            <div className="alert-cta-copy">
              <span className="alert-cta-icon">
                <i className="fas fa-bell" />
              </span>
              <div>
                <span className="section-kicker">Restez en avance</span>
                <h2>Ne manquez plus aucune offre</h2>
                <p>
                  Indiquez un mot-clé : nous vous écrivons dès qu'une nouvelle opportunité
                  correspond à votre recherche.
                </p>
                {isStudent && alertCount > 0 && (
                  <span className="alert-cta-count">
                    <i className="fas fa-check-circle" /> {alertCount} alerte
                    {alertCount > 1 ? 's' : ''} active{alertCount > 1 ? 's' : ''}
                  </span>
                )}
              </div>
            </div>

            {isStudent ? (
              <form className="alert-cta-form" onSubmit={handleCreateAlert}>
                <label className="sr-only" htmlFor="alert-keyword">
                  Mot-clé à surveiller
                </label>
                <input
                  id="alert-keyword"
                  type="text"
                  placeholder="Ex : Développeur web"
                  value={alertKeyword}
                  onChange={(event) => setAlertKeyword(event.target.value)}
                  maxLength={100}
                />
                <button type="submit" disabled={alertState === 'saving'}>
                  {alertState === 'saving' ? 'Activation…' : 'Activer l’alerte'}
                </button>
                {alertMessage && (
                  <p className={`alert-cta-message is-${alertState}`} role="status">
                    {alertMessage}
                  </p>
                )}
              </form>
            ) : (
              <div className="alert-cta-actions">
                {isAuthenticated ? (
                  <p className="alert-cta-note">
                    Les alertes sont réservées aux étudiants.
                  </p>
                ) : (
                  <>
                    <Link to={loginUrl('/')} className="btn btn-primary">
                      Se connecter <i className="fas fa-arrow-right" />
                    </Link>
                    <Link to="/inscription" className="btn btn-secondary">
                      Créer un compte
                    </Link>
                  </>
                )}
              </div>
            )}
          </div>
        </div>
      </section>

      <section className="enterprise-cta-section">
        <div className="enterprise-cta-container reveal">
          <div className="cta-content">
            <h2>
              Vous êtes une <span className="accent-secondary">entreprise</span> ?
            </h2>
            <p>
              Recrutez les meilleurs talents africains et trouvez l'expertise dont vous avez
              besoin.
            </p>
            {!isAuthenticated && (
              <Link to="/connexion" className="btn btn-primary">
                Se connecter <i className="fas fa-arrow-right" />
              </Link>
            )}
          </div>
          <div className="cta-visual">
            <div className="visual-badge">
              <i className="fas fa-briefcase" />
              <span>Recrutement</span>
            </div>
          </div>
        </div>
      </section>
    </>
  );
}
