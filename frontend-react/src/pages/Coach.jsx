import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import { api } from '../lib/api.js';
import { useAuth } from '../lib/auth.jsx';

const BESOINS = [
  { value: 'CV', label: 'Relire et améliorer mon CV' },
  { value: 'Orientation', label: 'Choisir une voie / orienter ma recherche' },
  { value: 'Offres', label: 'Trouver des offres adaptées à mon profil' },
  { value: 'Entretien', label: 'Préparer un entretien' },
  { value: 'Autre', label: 'Autre demande' },
];

// Chaque accompagnement a sa couleur, comme les types d'offres sur /offres.
const BESOIN_TONES = {
  CV: 'blue',
  Orientation: 'teal',
  Offres: 'violet',
  Entretien: 'amber',
  Autre: 'blue',
};

const toneForBesoin = (besoin) => BESOIN_TONES[besoin] || 'blue';

const BENEFITS = [
  {
    icon: 'fa-file-alt',
    tone: 'blue',
    title: 'Un CV qui convainc',
    text: 'Structure, clarté, mots-clés : votre CV est relu ligne par ligne et adapté aux offres que vous visez.',
  },
  {
    icon: 'fa-compass',
    tone: 'teal',
    title: 'Une recherche ciblée',
    text: 'Ensemble, définissons votre cible, les secteurs à explorer et les critères de vos alertes.',
  },
  {
    icon: 'fa-comments',
    tone: 'violet',
    title: 'Un entretien préparé',
    text: 'Questions fréquentes, récit de votre parcours, points à mettre en avant : vous arrivez prêt.',
  },
];

const STEPS = [
  { number: '01', tone: 'blue', title: 'Décrivez votre besoin', text: 'Quelques lignes suffisent pour commencer.' },
  { number: '02', tone: 'teal', title: 'Nous vous contactons', text: 'Un coach lit votre demande et revient vers vous.' },
  { number: '03', tone: 'violet', title: 'Vous avancez', text: 'Vous repartez avec des conseils concrets et un plan d’action.' },
];

export default function Coach() {
  const { user, userType } = useAuth();
  const prenom = userType === 'etudiant' ? user?.prenom || '' : '';
  const nom = userType === 'etudiant' ? user?.nom || '' : '';
  const email = userType === 'etudiant' ? user?.email || '' : '';
  const telephone = userType === 'etudiant' ? user?.phone_number || '' : '';

  const [form, setForm] = useState({
    prenom,
    nom,
    email,
    telephone,
    besoin: '',
    message: '',
  });
  const [state, setState] = useState('idle');
  const [feedback, setFeedback] = useState('');

  useEffect(() => {
    document.title = 'Solliciter un coach - Stage Up';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  const handleChange = (event) => {
    const { name, value } = event.target;
    setForm((current) => ({ ...current, [name]: value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setState('saving');
    setFeedback('');
    try {
      await api.post('/coach/', form);
      setState('success');
      setFeedback('Votre demande a bien été envoyée. Un coach vous contactera très bientôt.');
    } catch (error) {
      setState('error');
      setFeedback(error?.message || "Impossible d'envoyer votre demande pour le moment.");
    }
  };

  const resetForm = () => {
    setForm((current) => ({ ...current, besoin: '', message: '' }));
    setState('idle');
    setFeedback('');
  };

  return (
    <section className="coach-page">
      <div className="coach-container">
        <header className="coach-hero reveal">
          <span className="coach-kicker">
            <i className="fas fa-hands-helping" aria-hidden="true" /> Accompagnement personnalisé
          </span>
          <h1>Un coach pour vous aider à avancer</h1>
          <p className="coach-lead">
            Vous ne savez pas par où commencer, votre CV ne décolle pas ou un entretien
            vous stresse ? Décrivez votre situation : un coach Stage Up vous répond avec
            des conseils adaptés à votre parcours et à vos objectifs.
          </p>
          <div className="coach-hero-actions">
            <a href="#demande-coach" className="btn btn-primary">
              Solliciter un coach <i className="fas fa-arrow-down" aria-hidden="true" />
            </a>
            <Link to="/cv-conforme" className="btn btn-secondary">
              Voir le guide du CV
            </Link>
          </div>
        </header>

        <div className="coach-benefits reveal">
          {BENEFITS.map((item) => (
            <article className={`coach-benefit tone-${item.tone}`} key={item.title}>
              <span className="coach-benefit-icon">
                <i className={`fas ${item.icon}`} aria-hidden="true" />
              </span>
              <h2>{item.title}</h2>
              <p>{item.text}</p>
            </article>
          ))}
        </div>

        <section className="coach-steps reveal" aria-label="Comment ça se passe">
          {STEPS.map((step) => (
            <div className={`coach-step tone-${step.tone}`} key={step.number}>
              <span>{step.number}</span>
              <strong>{step.title}</strong>
              <p>{step.text}</p>
            </div>
          ))}
        </section>

        <section
          className={`coach-form-card reveal tone-${toneForBesoin(form.besoin)}`}
          id="demande-coach"
        >
          {state === 'success' ? (
            <div className="coach-success" role="status">
              <span className="coach-success-icon">
                <i className="fas fa-check" aria-hidden="true" />
              </span>
              <h2>Demande envoyée !</h2>
              <p>{feedback}</p>
              <div className="coach-success-actions">
                <button type="button" className="btn btn-primary" onClick={resetForm}>
                  Faire une autre demande
                </button>
                <Link to="/offres" className="btn btn-secondary">
                  Explorer les offres
                </Link>
              </div>
            </div>
          ) : (
            <>
              <div className="coach-form-heading">
                <span className="coach-form-icon">
                  <i className="fas fa-paper-plane" aria-hidden="true" />
                </span>
                <div>
                  <h2>Solliciter un coach</h2>
                  <p>
                    Remplissez ce formulaire en quelques minutes. Les champs marqués
                    d’un astérisque sont obligatoires.
                  </p>
                </div>
              </div>

              <form onSubmit={handleSubmit} className="coach-form">
                <div className="coach-form-grid">
                  <div className="coach-field">
                    <label htmlFor="coach-prenom">Prénom *</label>
                    <input
                      id="coach-prenom"
                      name="prenom"
                      value={form.prenom}
                      onChange={handleChange}
                      placeholder="Votre prénom"
                      required
                      autoComplete="given-name"
                    />
                  </div>
                  <div className="coach-field">
                    <label htmlFor="coach-nom">Nom *</label>
                    <input
                      id="coach-nom"
                      name="nom"
                      value={form.nom}
                      onChange={handleChange}
                      placeholder="Votre nom"
                      required
                      autoComplete="family-name"
                    />
                  </div>
                  <div className="coach-field">
                    <label htmlFor="coach-email">Email *</label>
                    <input
                      id="coach-email"
                      name="email"
                      type="email"
                      value={form.email}
                      onChange={handleChange}
                      placeholder="vous@exemple.com"
                      required
                      autoComplete="email"
                    />
                  </div>
                  <div className="coach-field">
                    <label htmlFor="coach-telephone">Téléphone</label>
                    <input
                      id="coach-telephone"
                      name="telephone"
                      type="tel"
                      value={form.telephone}
                      onChange={handleChange}
                      placeholder="+221 77 000 00 00"
                      autoComplete="tel"
                    />
                  </div>
                </div>

                <div className="coach-field">
                  <label htmlFor="coach-besoin">Votre besoin *</label>
                  <select
                    id="coach-besoin"
                    name="besoin"
                    className={`coach-select tone-${toneForBesoin(form.besoin)}`}
                    value={form.besoin}
                    onChange={handleChange}
                    required
                  >
                    <option value="">Choisissez un accompagnement</option>
                    {BESOINS.map((option) => (
                      <option value={option.value} key={option.value}>
                        {option.label}
                      </option>
                    ))}
                  </select>
                  {form.besoin && (
                    <span className={`coach-need-chip tone-${toneForBesoin(form.besoin)}`}>
                      <i className="fas fa-circle" aria-hidden="true" />
                      {BESOINS.find((option) => option.value === form.besoin)?.label}
                    </span>
                  )}
                </div>

                <div className="coach-field">
                  <label htmlFor="coach-message">Décrivez votre demande *</label>
                  <textarea
                    id="coach-message"
                    name="message"
                    value={form.message}
                    onChange={handleChange}
                    placeholder="Votre niveau d'étude, votre cible, ce qui vous bloque et ce que vous attendez du coach…"
                    rows="6"
                    minLength="10"
                    required
                  />
                  <small>Quelques phrases suffisent ; soyez précis sur votre objectif.</small>
                </div>

                {state === 'error' && (
                  <p className="coach-error" role="alert">
                    <i className="fas fa-exclamation-circle" aria-hidden="true" /> {feedback}
                  </p>
                )}

                <div className="coach-form-footer">
                  <button
                    type="submit"
                    className={`btn btn-primary coach-submit tone-${toneForBesoin(form.besoin)}`}
                    disabled={state === 'saving'}
                  >
                    {state === 'saving' ? 'Envoi en cours…' : 'Envoyer ma demande'}
                    {state !== 'saving' && (
                      <i className="fas fa-arrow-right" aria-hidden="true" />
                    )}
                  </button>
                  <p className="coach-privacy">
                    <i className="fas fa-lock" aria-hidden="true" />
                    Vos informations servent uniquement à vous recontacter et ne sont
                    pas affichées publiquement.
                  </p>
                </div>
              </form>
            </>
          )}
        </section>
      </div>
    </section>
  );
}
