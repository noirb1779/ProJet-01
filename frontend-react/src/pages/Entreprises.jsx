import { useEffect, useMemo, useState } from 'react';
import { api } from '../lib/api.js';
import FilterSelect from '../components/FilterSelect.jsx';

const SECTORS = [
  { value: '', label: 'Tous les secteurs' },
  { value: 'tech', label: 'Technology' },
  { value: 'finance', label: 'Finance' },
  { value: 'health', label: 'Health' },
  { value: 'other', label: 'Autres' },
];

export default function Entreprises() {
  const [companies, setCompanies] = useState([]);
  const [keyword, setKeyword] = useState('');
  const [sector, setSector] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    document.title = 'Entreprises - Stage Up';
    api
      .get('/entreprises/')
      .then(setCompanies)
      .catch(() => setError('Impossible de charger la liste des entreprises.'));
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  const filtered = useMemo(() => {
    const term = keyword.trim().toLowerCase();
    return companies.filter((company) => {
      const matchesKeyword = String(company.company || '').toLowerCase().includes(term);
      const matchesSector =
        !sector || String(company.industry || '').toLowerCase() === sector.toLowerCase();
      return matchesKeyword && matchesSector;
    });
  }, [companies, keyword, sector]);

  return (
    <>
      <section className="page-header">
        <div className="content-container">
          <h1>
            Nos <span className="accent-primary">Entreprises Partenaires</span>
          </h1>
          <p>
            Découvrez les meilleures entreprises d'Afrique qui recrutent et proposent des
            opportunités exceptionnelles.
          </p>
        </div>
      </section>

      <section className="search-filters">
        <div className="content-container">
          <div className="filter-container">
            <div className="filter-group">
              <label htmlFor="keyword-search">Recherche</label>
              <input
                id="keyword-search"
                type="text"
                placeholder="Nom d'entreprise..."
                value={keyword}
                onChange={(event) => setKeyword(event.target.value)}
              />
            </div>
            <FilterSelect
              id="sector-filter"
              label="Secteur d'activité"
              value={sector}
              options={SECTORS}
              onChange={setSector}
            />
            <button
              type="button"
              className="filter-btn"
              onClick={() => {
                /* le filtrage est déjà appliqué en temps réel */
              }}
            >
              <i className="fas fa-search" style={{ marginRight: 8 }} /> Filtrer
            </button>
          </div>
        </div>
      </section>

      <section className="content-section">
        <div className="content-container">
          <div className="content-header">
            <h2>Parcourez les entreprises</h2>
            <p>
              Cliquez sur une entreprise pour voir plus de détails et les offres disponibles.
            </p>
          </div>
          <div className="cards-container" id="dynamic-company-cards">
            {error && <p style={{ color: 'var(--error)' }}>{error}</p>}
            {!error && filtered.length === 0 && (
              <p>Aucune entreprise ne correspond à votre recherche.</p>
            )}
            {!error &&
              filtered.map((company) => (
                <div className="company-card reveal" key={company.id}>
                  <div className="card-header">
                    {company.logo_url ? (
                      <img className="company-logo" src={company.logo_url} alt={company.company} />
                    ) : (
                      <div className="company-logo-placeholder">
                        <i className="fas fa-building" />
                      </div>
                    )}
                  </div>
                  <div className="card-body">
                    <h3>{company.company}</h3>
                    <p className="industry">{company.industry || 'Industrie'}</p>
                  </div>
                </div>
              ))}
          </div>
        </div>
      </section>
    </>
  );
}
