import { useEffect, useMemo, useRef, useState } from 'react';
import { createPortal } from 'react-dom';
import { Link, useSearchParams } from 'react-router-dom';
import { api } from '../lib/api.js';
import { useAccess } from '../lib/access.js';
import SearchBar from '../components/SearchBar.jsx';
import SourceLogo from '../components/SourceLogo.jsx';
import { getOfferFreshness, freshnessLabel, NEW_OFFER_DAYS } from '../lib/offerUtils.js';

const PAGE_SIZE = 12;

function buildPageList(current, total) {
  const kept = [...new Set([1, total, current - 1, current, current + 1])]
    .filter((page) => page >= 1 && page <= total)
    .sort((a, b) => a - b);
  const pages = [];
  kept.forEach((page, index) => {
    if (index > 0 && page - kept[index - 1] > 1) pages.push(`gap-${page}`);
    pages.push(page);
  });
  return pages;
}

function safeExternalUrl(value) {
  if (typeof value !== 'string') return null;
  const trimmed = value.trim();
  return /^https?:\/\//i.test(trimmed) ? trimmed : null;
}

function formatShortDate(value) {
  if (!value) return '';
  const match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return String(value);
  return `${match[3]}/${match[2]}/${match[1]}`;
}

const COUNTRY_GROUPS = {
  Afrique: [
    'Afrique', 'Afrique du Sud', 'Kenya', 'Nigeria', 'Ghana', 'Égypte', 'Maroc',
    'Algérie', 'Tunisie', 'Sénégal', "Côte d'Ivoire", 'Cameroun', 'Ouganda',
    'Tanzanie', 'Rwanda', 'Éthiopie', 'Gabon', 'Madagascar', 'Burkina Faso',
    'République démocratique du Congo', 'République du Congo', 'Tchad', 'Bénin',
    'Togo', 'République centrafricaine', 'Niger', 'Burundi', 'Comores', 'Mali',
    'Djibouti', 'Zambie', 'Zimbabwe', 'Namibie', 'Mozambique', 'Malawi',
    'Botswana', 'Guinée', 'Sierra Leone', 'Somalie', 'Soudan', 'Maurice',
  ],
  Europe: [
    'Europe', 'France', 'Royaume-Uni', 'Allemagne', 'Espagne', 'Italie',
    'Belgique', 'Suisse', 'Pays-Bas', 'Portugal', 'Irlande',
  ],
  Amérique: ['Amérique', 'États-Unis', 'Canada'],
};

function normalizeCountry(value) {
  return String(value || '')
    .normalize('NFD')
    .replace(/[\u0300-\u036f]/g, '')
    .toLowerCase();
}

function matchesCountry(country, wanted) {
  if (!wanted) return true;
  const current = normalizeCountry(country);
  const target = normalizeCountry(wanted);
  if (current === target) return true;
  const group = COUNTRY_GROUPS[wanted];
  return Boolean(group?.some((item) => normalizeCountry(item) === current));
}

function detailFact(label, value) {
  if (value === null || value === undefined || !String(value).trim()) return null;
  return (
    <div className="detail-fact" key={label}>
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}

export default function Offres() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { isStudent, isAuthenticated, loginUrl } = useAccess();
  const initialValues = {
    keyword: searchParams.get('q') || '',
    type: searchParams.get('type') || '',
    sector: searchParams.get('secteur') || '',
    location: searchParams.get('lieu') || '',
    country: searchParams.get('pays') || '',
  };

  const [offers, setOffers] = useState([]);
  const [error, setError] = useState('');
  const [filters, setFilters] = useState(initialValues);
  const [debouncedKeyword, setDebouncedKeyword] = useState(initialValues.keyword);
  const [selectedOffer, setSelectedOffer] = useState(null);
  const [searchKey, setSearchKey] = useState(0);
  const [alertBusy, setAlertBusy] = useState(false);
  const [alertDone, setAlertDone] = useState(false);
  const [alertFeedback, setAlertFeedback] = useState('');
  const [currentPage, setCurrentPage] = useState(1);
  const gridRef = useRef(null);
  const closeButtonRef = useRef(null);
  const lastFocusedRef = useRef(null);

  useEffect(() => {
    document.title = 'Offres et Emplois - Stage Up';
    api
      .get('/offres/public/')
      .then(setOffers)
      .catch(() => setError('Impossible de charger les offres.'));
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  useEffect(() => {
    const timer = setTimeout(() => setDebouncedKeyword(filters.keyword), 140);
    return () => clearTimeout(timer);
  }, [filters.keyword]);

  const filtered = useMemo(() => {
    const term = debouncedKeyword.trim().toLowerCase();
    return offers.filter((offer) => {
      const matchesKeyword =
        String(offer.title || '').toLowerCase().includes(term) ||
        String(offer.company || '').toLowerCase().includes(term);
      const matchesType = !filters.type || offer.type === filters.type;
      const matchesSector = !filters.sector || offer.sector === filters.sector;
      const offerLocation = String(offer.location || '').toLowerCase();
      const matchesLocation =
        !filters.location ||
        offerLocation === filters.location.toLowerCase() ||
        (filters.location === 'Remote' &&
          /remote|distance|télétravail|teletravail/.test(offerLocation));
      const matchesCountryFilter = matchesCountry(offer.country, filters.country);
      return matchesKeyword && matchesType && matchesSector && matchesLocation && matchesCountryFilter;
    });
  }, [offers, debouncedKeyword, filters.type, filters.sector, filters.location, filters.country]);

  // Alterne les types et les sources pour éviter des pages entières d'offres similaires.
  const diversifiedOffers = useMemo(() => {
    const groups = new Map();
    filtered.forEach((offer) => {
      const key = `${offer.type || 'Offre'}|${offer.source_name || 'Source diverse'}`;
      if (!groups.has(key)) groups.set(key, []);
      groups.get(key).push(offer);
    });
    const result = [];
    let remaining = true;
    while (remaining) {
      remaining = false;
      groups.forEach((list) => {
        const offer = list.shift();
        if (offer) {
          result.push(offer);
          remaining = true;
        }
      });
    }
    return result;
  }, [filtered]);

  const totalPages = Math.max(1, Math.ceil(diversifiedOffers.length / PAGE_SIZE));
  const visibleOffers = diversifiedOffers.slice(
    (currentPage - 1) * PAGE_SIZE,
    currentPage * PAGE_SIZE,
  );

  useEffect(() => {
    setCurrentPage(1);
  }, [debouncedKeyword, filters.type, filters.sector, filters.location, filters.country]);

  const goToPage = (page) => {
    const target = Math.min(Math.max(page, 1), totalPages);
    setCurrentPage(target);
    gridRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' });
  };

  const resetFilters = () => {
    setSearchParams({});
    setFilters({ keyword: '', type: '', sector: '', location: '', country: '' });
    setAlertDone(false);
    setAlertFeedback('');
    setCurrentPage(1);
    setSearchKey((key) => key + 1);
  };

  const createAlertFromFilters = async () => {
    setAlertBusy(true);
    setAlertFeedback('');
    try {
      await api.post('/alertes/', {
        nom: 'Alerte depuis ma recherche',
        mots_cles: filters.keyword,
        type_offre: filters.type,
        secteur: filters.sector,
        lieu: filters.location,
      });
      setAlertDone(true);
      setAlertFeedback(
        'Alerte créée ! Nous vous préviendrons par email dès qu’une offre correspondra.',
      );
    } catch (error) {
      setAlertFeedback(error?.message || 'Impossible de créer l’alerte pour le moment.');
    } finally {
      setAlertBusy(false);
    }
  };

  useEffect(() => {
    if (!selectedOffer) return undefined;
    lastFocusedRef.current = document.activeElement;
    document.body.classList.add('modal-open');
    closeButtonRef.current?.focus();

    const onKeyDown = (event) => {
      if (event.key === 'Escape') setSelectedOffer(null);
    };
    document.addEventListener('keydown', onKeyDown);
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.body.classList.remove('modal-open');
      lastFocusedRef.current?.focus?.();
    };
  }, [selectedOffer]);

  const sourceUrl = safeExternalUrl(selectedOffer?.source_url);
  const selectedFreshness = selectedOffer ? getOfferFreshness(selectedOffer) : null;

  return (
    <>
      <section className="page-header">
        <div className="content-container">
          <h1>
            Trouvez votre <span className="accent-primary">prochaine opportunité</span>
          </h1>
          <p>
            Découvrez des offres d'emploi et de stage en France, en Amérique, au Canada,
            en Afrique et partout ailleurs.
          </p>
        </div>
      </section>

      <SearchBar
        key={searchKey}
        initialValues={initialValues}
        onChange={setFilters}
        resultCount={filtered.length}
        suggestions={offers}
      />

      <section className="content-section">
        <div className="content-container">
          <div className="content-header">
            <h2>Offres disponibles</h2>
            <p>Consultez les meilleures opportunités d'emploi et de stage.</p>
            <div className="offers-legend" aria-label="Légende des offres">
              <span className="legend-item">
                <span className="legend-dot is-new" /> Nouvelle arrivée
              </span>
              <span className="legend-item">
                <span className="legend-dot is-old" /> Offre ancienne (7 j et +)
              </span>
              <span className="legend-note">
                Vert = moins de {NEW_OFFER_DAYS} jours · Rouge = 7 j et plus, retirée
                automatiquement le 8e jour.
              </span>
            </div>
          </div>
          <div className="offers-grid" id="offers-grid" ref={gridRef}>
            {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
            {!error && filtered.length === 0 && (
              <div className="offers-empty">
                <span className="offers-empty-icon">
                  <i className="fas fa-magnifying-glass" aria-hidden="true" />
                </span>
                <h3>
                  {offers.length === 0
                    ? 'Aucune offre publiée pour le moment'
                    : 'Aucune offre ne correspond à votre recherche'}
                </h3>
                <p>
                  Élargissez vos critères ou créez une alerte : nous vous préviendrons dès
                  qu’une nouvelle opportunité arrivera.
                </p>
                <div className="offers-empty-actions">
                  {isStudent ? (
                    <button
                      type="button"
                      className="btn btn-primary"
                      onClick={createAlertFromFilters}
                      disabled={alertBusy || alertDone}
                    >
                      <i className="fas fa-bell" aria-hidden="true" />
                      {alertDone ? 'Alerte créée' : alertBusy ? 'Création…' : 'Créer une alerte'}
                    </button>
                  ) : isAuthenticated ? (
                    <p className="offers-empty-note">
                      Les alertes personnalisées sont réservées aux comptes étudiants.
                    </p>
                  ) : (
                    <Link to={loginUrl('/offres')} className="btn btn-primary">
                      Se connecter pour être alerté <i className="fas fa-arrow-right" />
                    </Link>
                  )}
                  <button type="button" className="btn btn-secondary" onClick={resetFilters}>
                    Réinitialiser les filtres
                  </button>
                </div>
                {alertFeedback && (
                  <p className={`offers-empty-feedback${alertDone ? ' is-success' : ''}`} role="status">
                    {alertFeedback}
                  </p>
                )}
              </div>
            )}
            {!error &&
              visibleOffers.map((offer, index) => {
                const offerSourceUrl = safeExternalUrl(offer.source_url);
                const freshness = getOfferFreshness(offer);
                return (
                  <div
                    className={`offer-card is-${freshness}`}
                    role="button"
                    tabIndex={0}
                    aria-label={`Voir le détail de ${offer.title}`}
                    key={offer.id}
                    style={{ '--stagger': Math.min(index, 13) }}
                    onClick={() => setSelectedOffer(offer)}
                    onKeyDown={(event) => {
                      if (event.target === event.currentTarget && (event.key === 'Enter' || event.key === ' ')) {
                        event.preventDefault();
                        setSelectedOffer(offer);
                      }
                    }}
                  >
                    <div className="offer-header">
                      <div className="offer-title">
                        <h3>{offer.title}</h3>
                        <p className="offer-company">{offer.company}</p>
                      </div>
                      <span className="offer-badges">
                        <span
                          className={`offer-badge badge-${String(offer.type || 'offre').toLowerCase()}`}
                        >
                          {offer.type}
                        </span>
                        <span className={`freshness-badge is-${freshness}`}>
                          <i
                            className={`fas ${freshness === 'new' ? 'fa-star' : 'fa-clock'}`}
                            aria-hidden="true"
                          />
                          {freshnessLabel(freshness)}
                        </span>
                      </span>
                    </div>
                    <div className="offer-meta">
                      <span className="meta-item">
                        <i className="fas fa-map-marker-alt" />{' '}
                        <span>{offer.location || 'À distance'}</span>
                      </span>
                      <span className="meta-item">
                        <i className="fas fa-globe" />{' '}
                        <span>{offer.country || 'International'}</span>
                      </span>
                      <span className="meta-item">
                        <i className="fas fa-briefcase" /> <span>{offer.sector || 'Divers'}</span>
                      </span>
                      <span className="meta-item">
                        <i className="fas fa-calendar" />{' '}
                        <span>
                          {offer.date_publication || offer.date_creation || 'Récent'}
                        </span>
                      </span>
                    </div>
                    <p className="offer-description">
                      {offer.resume || offer.description || 'Description non disponible'}
                    </p>
                    {offer.is_scraped && (
                      <p className="source-tag">
                        <SourceLogo
                          sourceName={offer.source_name}
                          sourceUrl={offer.source_url}
                        />
                        Importée · {offer.source_name || 'Source externe'}
                      </p>
                    )}
                    <div className="offer-footer">
                      <button type="button" className="offer-btn">
                        Voir le détail
                      </button>
                      {offerSourceUrl && (
                        <a
                          className="offer-source-link"
                          href={offerSourceUrl}
                          target="_blank"
                          rel="noopener noreferrer"
                          aria-label="Ouvrir l'annonce d'origine"
                          title="Ouvrir l'annonce d'origine"
                          onClick={(event) => event.stopPropagation()}
                        >
                          <i className="fas fa-external-link-alt" />
                        </a>
                      )}
                    </div>
                  </div>
                );
              })}
          </div>

          {!error && filtered.length > PAGE_SIZE && (
            <nav className="offers-pagination" aria-label="Navigation entre les pages d'offres">
              <button
                type="button"
                className="pagination-btn"
                onClick={() => goToPage(currentPage - 1)}
                disabled={currentPage === 1}
                aria-label="Page précédente"
              >
                <i className="fas fa-chevron-left" aria-hidden="true" /> Précédent
              </button>

              <div className="pagination-pages">
                {buildPageList(currentPage, totalPages).map((item) =>
                  typeof item === 'number' ? (
                    <button
                      type="button"
                      key={item}
                      className={`pagination-page${item === currentPage ? ' is-active' : ''}`}
                      onClick={() => goToPage(item)}
                      aria-label={`Page ${item}`}
                      aria-current={item === currentPage ? 'page' : undefined}
                    >
                      {item}
                    </button>
                  ) : (
                    <span className="pagination-gap" key={item} aria-hidden="true">
                      …
                    </span>
                  ),
                )}
              </div>

              <button
                type="button"
                className="pagination-btn"
                onClick={() => goToPage(currentPage + 1)}
                disabled={currentPage === totalPages}
                aria-label="Page suivante"
              >
                Suivant <i className="fas fa-chevron-right" aria-hidden="true" />
              </button>

              <p className="pagination-summary" role="status">
                Page {currentPage} sur {totalPages} ·{' '}
                {filtered.length} offre{filtered.length > 1 ? 's' : ''} trouvée
                {filtered.length > 1 ? 's' : ''}
              </p>
            </nav>
          )}
        </div>
      </section>

      {createPortal(
        <div
          className={`modal-overlay offer-detail-modal${selectedOffer ? ' visible' : ''}`}
          role="dialog"
          aria-modal="true"
          aria-labelledby="detail-title"
          aria-hidden={selectedOffer ? 'false' : 'true'}
          onClick={(event) => {
            if (event.target === event.currentTarget) setSelectedOffer(null);
          }}
        >
          <div className="offer-detail-panel" role="document">
            <button
              type="button"
              className="offer-detail-close"
              ref={closeButtonRef}
              aria-label="Fermer la vue détaillée"
              onClick={() => setSelectedOffer(null)}
            >
              <i className="fas fa-times" />
            </button>
            {selectedOffer && (
              <div id="detail-content">
                <div className="detail-eyebrow">
                  {selectedOffer.is_scraped && (
                    <SourceLogo
                      sourceName={selectedOffer.source_name}
                      sourceUrl={selectedOffer.source_url}
                      size={24}
                    />
                  )}
                  <i className={`fas ${selectedOffer.is_scraped ? 'fa-link' : 'fa-briefcase'}`} />{' '}
                  {selectedOffer.is_scraped ? 'Offre importée' : 'Offre'}
                  <span className={`freshness-badge is-${selectedFreshness}`}>
                    <i
                      className={`fas ${selectedFreshness === 'new' ? 'fa-star' : 'fa-clock'}`}
                      aria-hidden="true"
                    />
                    {freshnessLabel(selectedFreshness)}
                  </span>
                </div>
                <h2 id="detail-title">{selectedOffer.title}</h2>
                <p className="detail-subtitle">{selectedOffer.company}</p>
                <div className="detail-facts">
                  {detailFact('Entreprise', selectedOffer.company)}
                  {detailFact('Type de contrat', selectedOffer.type)}
                  {detailFact('Lieu', selectedOffer.location || 'À distance')}
                  {detailFact('Pays / région', selectedOffer.country || 'International')}
                  {detailFact('Secteur', selectedOffer.sector)}
                  {detailFact('Rémunération', selectedOffer.salary)}
                  {detailFact('Durée', selectedOffer.duration)}
                  {detailFact('Publication', formatShortDate(selectedOffer.date_publication))}
                  {detailFact('Référence', selectedOffer.source_key)}
                  {detailFact('Ajoutée le', formatShortDate(selectedOffer.date_creation))}
                  {detailFact('Source', selectedOffer.source_name)}
                </div>
                <div className="detail-description">
                  <h3>Description complète</h3>
                  <p>
                    {selectedOffer.description || 'Description non disponible'}
                  </p>
                </div>
                {sourceUrl && (
                  <a className="detail-source" href={sourceUrl} target="_blank" rel="noopener noreferrer">
                    <span>
                      <strong>Voir l'annonce originale</strong>
                      <small>{selectedOffer.source_name || "Site d'origine"}</small>
                    </span>
                    <i className="fas fa-arrow-up-right-from-square" />
                  </a>
                )}
              </div>
            )}
          </div>
        </div>,
        document.body,
      )}
    </>
  );
}
