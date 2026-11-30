import { useEffect, useMemo, useRef, useState } from 'react';
import FilterSelect from './FilterSelect.jsx';

const TYPES = [
  { value: '', label: 'Tous les types' },
  { value: 'Stage', label: 'Stage' },
  { value: 'Emploi', label: 'Emploi' },
  { value: 'Alternance', label: 'Alternance' },
  { value: 'Formation', label: 'Formation' },
];

const SECTORS = [
  { value: '', label: 'Tous les secteurs' },
  { value: 'Informatique', label: 'Informatique' },
  { value: 'Marketing', label: 'Marketing' },
  { value: 'Finance', label: 'Finance' },
  { value: 'Santé', label: 'Santé' },
];

const LOCATIONS = [
  { value: '', label: 'Toutes les localisations' },
  { value: 'Douala', label: 'Douala' },
  { value: 'Yaoundé', label: 'Yaoundé' },
  { value: 'Remote', label: 'Télétravail' },
];

const COUNTRIES = [
  { value: '', label: 'Tous les pays' },
  { value: 'Afrique', label: 'Afrique (tous les pays)' },
  { value: 'Europe', label: 'Europe (tous les pays)' },
  { value: 'Amérique', label: 'Amérique (USA + Canada)' },
  { value: 'International', label: 'International' },
  { value: 'France', label: 'France' },
  { value: 'Royaume-Uni', label: 'Royaume-Uni' },
  { value: 'Allemagne', label: 'Allemagne' },
  { value: 'Espagne', label: 'Espagne' },
  { value: 'Italie', label: 'Italie' },
  { value: 'Belgique', label: 'Belgique' },
  { value: 'Suisse', label: 'Suisse' },
  { value: 'Pays-Bas', label: 'Pays-Bas' },
  { value: 'Portugal', label: 'Portugal' },
  { value: 'Irlande', label: 'Irlande' },
  { value: 'États-Unis', label: 'États-Unis' },
  { value: 'Canada', label: 'Canada' },
  { value: 'Afrique du Sud', label: 'Afrique du Sud' },
  { value: 'Kenya', label: 'Kenya' },
  { value: 'Nigeria', label: 'Nigeria' },
  { value: 'Ghana', label: 'Ghana' },
  { value: 'Égypte', label: 'Égypte' },
  { value: 'Maroc', label: 'Maroc' },
  { value: 'Algérie', label: 'Algérie' },
  { value: 'Tunisie', label: 'Tunisie' },
  { value: 'Sénégal', label: 'Sénégal' },
  { value: "Côte d'Ivoire", label: "Côte d'Ivoire" },
  { value: 'Cameroun', label: 'Cameroun' },
  { value: 'Ouganda', label: 'Ouganda' },
  { value: 'Tanzanie', label: 'Tanzanie' },
  { value: 'Rwanda', label: 'Rwanda' },
  { value: 'Éthiopie', label: 'Éthiopie' },
  { value: 'Gabon', label: 'Gabon' },
  { value: 'Madagascar', label: 'Madagascar' },
  { value: 'Burkina Faso', label: 'Burkina Faso' },
  { value: 'République démocratique du Congo', label: 'RD Congo' },
  { value: 'République du Congo', label: 'République du Congo' },
  { value: 'Tchad', label: 'Tchad' },
  { value: 'Bénin', label: 'Bénin' },
  { value: 'Togo', label: 'Togo' },
  { value: 'République centrafricaine', label: 'République centrafricaine' },
  { value: 'Niger', label: 'Niger' },
  { value: 'Burundi', label: 'Burundi' },
  { value: 'Comores', label: 'Comores' },
  { value: 'Mali', label: 'Mali' },
  { value: 'Djibouti', label: 'Djibouti' },
  { value: 'Zambie', label: 'Zambie' },
  { value: 'Zimbabwe', label: 'Zimbabwe' },
  { value: 'Namibie', label: 'Namibie' },
  { value: 'Mozambique', label: 'Mozambique' },
  { value: 'Malawi', label: 'Malawi' },
  { value: 'Botswana', label: 'Botswana' },
  { value: 'Guinée', label: 'Guinée' },
  { value: 'Sierra Leone', label: 'Sierra Leone' },
  { value: 'Somalie', label: 'Somalie' },
  { value: 'Soudan', label: 'Soudan' },
  { value: 'Maurice', label: 'Maurice' },
  { value: 'Colombie', label: 'Colombie' },
  { value: 'Kirghizistan', label: 'Kirghizistan' },
  { value: 'Malaisie', label: 'Malaisie' },
  { value: 'Taïwan', label: 'Taïwan' },
  { value: 'Singapour', label: 'Singapour' },
];

export default function SearchBar({ initialValues, onChange, onSubmit, resultCount, suggestions = [] }) {
  const [values, setValues] = useState({
    keyword: '',
    type: '',
    sector: '',
    location: '',
    country: '',
    ...initialValues,
  });
  const [searching, setSearching] = useState(false);
  const [suggestionsOpen, setSuggestionsOpen] = useState(false);
  const [activeSuggestion, setActiveSuggestion] = useState(-1);
  const keywordRef = useRef(null);

  const matches = useMemo(() => {
    const term = values.keyword.trim().toLowerCase();
    if (term.length < 2 || !Array.isArray(suggestions)) return [];
    const seen = new Set();
    return suggestions
      .filter((offer) => {
        const title = String(offer.title || '').toLowerCase();
        const company = String(offer.company || '').toLowerCase();
        return title.includes(term) || company.includes(term);
      })
      .filter((offer) => {
        if (seen.has(offer.id)) return false;
        seen.add(offer.id);
        return true;
      })
      .slice(0, 5);
  }, [suggestions, values.keyword]);

  useEffect(() => {
    const onPointerDown = (event) => {
      if (!keywordRef.current?.contains(event.target)) setSuggestionsOpen(false);
    };
    document.addEventListener('mousedown', onPointerDown);
    document.addEventListener('touchstart', onPointerDown);
    return () => {
      document.removeEventListener('mousedown', onPointerDown);
      document.removeEventListener('touchstart', onPointerDown);
    };
  }, []);

  const apply = (next) => {
    setValues(next);
    onChange?.(next);
  };

  const updateKeyword = (event) => {
    apply({ ...values, keyword: event.target.value });
    setSuggestionsOpen(true);
    setActiveSuggestion(-1);
  };

  const updateField = (field) => (value) => apply({ ...values, [field]: value });

  const chooseSuggestion = (offer) => {
    const next = { ...values, keyword: offer.title };
    apply(next);
    setSuggestionsOpen(false);
    setActiveSuggestion(-1);
    onSubmit?.(next);
  };

  const handleKeywordKeyDown = (event) => {
    if (event.key === 'Escape') {
      setSuggestionsOpen(false);
      setActiveSuggestion(-1);
      return;
    }

    if (!suggestionsOpen || matches.length === 0) {
      if (event.key === 'ArrowDown' && matches.length > 0) {
        event.preventDefault();
        setSuggestionsOpen(true);
        setActiveSuggestion(0);
      }
      return;
    }

    if (event.key === 'ArrowDown') {
      event.preventDefault();
      setActiveSuggestion((index) => (index + 1) % matches.length);
    } else if (event.key === 'ArrowUp') {
      event.preventDefault();
      setActiveSuggestion((index) => (index - 1 + matches.length) % matches.length);
    } else if (event.key === 'Enter') {
      event.preventDefault();
      chooseSuggestion(matches[activeSuggestion >= 0 ? activeSuggestion : 0]);
    }
  };

  const handleSubmit = (event) => {
    event.preventDefault();
    setSuggestionsOpen(false);
    setSearching(true);
    window.setTimeout(() => setSearching(false), 480);
    onSubmit?.(values);
  };

  const showSuggestions = suggestionsOpen && matches.length > 0;

  return (
    <section className="search-filters reveal" aria-label="Recherche d'offres">
      <div className="content-container">
        <form className="filter-container" role="search" onSubmit={handleSubmit}>
          <div
            ref={keywordRef}
            className={`filter-group search-keyword-group${values.keyword ? ' is-filled' : ''}`}
          >
            <label htmlFor="keyword-search">Recherche</label>
            <input
              id="keyword-search"
              type="text"
              role="combobox"
              aria-autocomplete="list"
              aria-expanded={showSuggestions}
              aria-controls="offer-suggestions"
              aria-activedescendant={
                showSuggestions && activeSuggestion >= 0
                  ? `offer-suggestion-${matches[activeSuggestion]?.id}`
                  : undefined
              }
              autoComplete="off"
              placeholder="Ex: Développeur Web..."
              value={values.keyword}
              onChange={updateKeyword}
              onFocus={() => {
                if (matches.length > 0) setSuggestionsOpen(true);
              }}
              onKeyDown={handleKeywordKeyDown}
            />

            {showSuggestions && (
              <div
                className="search-suggestions"
                id="offer-suggestions"
                role="listbox"
                aria-label="Suggestions d'offres"
              >
                {matches.map((offer, index) => (
                  <button
                    key={offer.id}
                    id={`offer-suggestion-${offer.id}`}
                    type="button"
                    role="option"
                    aria-selected={index === activeSuggestion}
                    className={`search-suggestion${index === activeSuggestion ? ' is-active' : ''}`}
                    onMouseEnter={() => setActiveSuggestion(index)}
                    onMouseDown={(event) => event.preventDefault()}
                    onClick={() => chooseSuggestion(offer)}
                  >
                    <i className="fas fa-briefcase" aria-hidden="true" />
                    <span className="search-suggestion-text">
                      <strong>{offer.title}</strong>
                      <small>{offer.company}</small>
                    </span>
                    <i className="fas fa-arrow-right" aria-hidden="true" />
                  </button>
                ))}
              </div>
            )}
          </div>

          <FilterSelect
            id="type-filter"
            label="Type de contrat"
            value={values.type}
            options={TYPES}
            onChange={updateField('type')}
          />

          <FilterSelect
            id="sector-filter"
            label="Secteur"
            value={values.sector}
            options={SECTORS}
            onChange={updateField('sector')}
          />

          <FilterSelect
            id="location-filter"
            label="Localisation"
            value={values.location}
            options={LOCATIONS}
            onChange={updateField('location')}
          />

          <FilterSelect
            id="country-filter"
            label="Pays / région"
            value={values.country}
            options={COUNTRIES}
            onChange={updateField('country')}
          />

          <button type="submit" className={`filter-btn${searching ? ' is-searching' : ''}`}>
            <span className="btn-sheen" />
            <span className="btn-icon">
              <i className="fas fa-search search-icon" aria-hidden="true" />
              <i className="fas fa-circle-notch btn-spinner" aria-hidden="true" />
            </span>
            <span className="btn-label">{searching ? 'Recherche' : 'Filtrer'}</span>
          </button>

          {resultCount !== null && resultCount !== undefined && (
            <span className="result-count" aria-live="polite">
              <strong>{resultCount}</strong> {resultCount > 1 ? 'offres' : 'offre'}
            </span>
          )}
        </form>
      </div>
    </section>
  );
}
