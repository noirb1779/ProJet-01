import { useEffect, useState } from 'react';
import { Link, useNavigate, useSearchParams } from 'react-router-dom';
import { api } from '../lib/api.js';
import { useAuth } from '../lib/auth.jsx';

const LEGACY_ROUTES = {
  'index.html': '/',
  'communaute.html': '/communaute',
  'entreprises.html': '/entreprises',
  'stage.html': '/offres',
  'inscription.html': '/inscription',
};

const ALLOWED_ROUTES = new Set(['/', '/entreprises', '/offres', '/communaute']);

function safeRedirect(value) {
  if (!value) return '/';
  let decoded = value;
  try {
    decoded = decodeURIComponent(value);
  } catch {
    return '/';
  }
  if (LEGACY_ROUTES[decoded]) return LEGACY_ROUTES[decoded];
  const path = decoded.split('?')[0];
  if (decoded.startsWith('/') && !decoded.startsWith('//') && ALLOWED_ROUTES.has(path)) {
    return decoded;
  }
  return '/';
}

export default function Connexion() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const { login, isAuthenticated } = useAuth();
  const [form, setForm] = useState({ email: '', mot_de_passe: '' });
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  const destination = safeRedirect(searchParams.get('redirect_url'));

  useEffect(() => {
    document.title = 'Connexion - Stage Up';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  const handleChange = (event) => {
    setForm((current) => ({ ...current, [event.target.name]: event.target.value }));
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const data = await api.post('/login/', form);
      login(data);
      setMessage({ type: 'success', text: data.message || 'Connexion réussie !' });
      navigate(destination, { replace: true });
    } catch (error) {
      setMessage({ type: 'error', text: error.message || 'Erreur de connexion.' });
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-container">
        <div className="auth-card">
          <div className="auth-header">
            <div className="auth-logo">
              <i className="fas fa-graduation-cap" />
              <span className="stage">Stage</span>
              <span className="up">Up</span>
            </div>
            <h1>Bienvenue</h1>
            <p>Connectez-vous pour accéder à vos offres</p>
          </div>

          {message && <p className={`auth-message ${message.type}`}>{message.text}</p>}
          {isAuthenticated && !message && (
            <p className="auth-message success">Vous êtes déjà connecté.</p>
          )}

          <form id="login-form" onSubmit={handleSubmit}>
            <div className="form-group">
              <label htmlFor="email">Adresse Email</label>
              <input
                id="email"
                name="email"
                type="email"
                placeholder="vous@exemple.com"
                value={form.email}
                onChange={handleChange}
                autoComplete="email"
                required
              />
            </div>

            <div className="form-group password-group">
              <label htmlFor="mot_de_passe">Mot de Passe</label>
              <div className="password-input-wrap">
                <input
                  id="mot_de_passe"
                  name="mot_de_passe"
                  type={showPassword ? 'text' : 'password'}
                  placeholder="••••••••"
                  value={form.mot_de_passe}
                  onChange={handleChange}
                  autoComplete="current-password"
                  required
                />
                <i
                  className={`fas ${showPassword ? 'fa-eye' : 'fa-eye-slash'} toggle-password`}
                  role="button"
                  tabIndex={0}
                  aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
                  onClick={() => setShowPassword((visible) => !visible)}
                  onKeyDown={(event) => {
                    if (event.key === 'Enter' || event.key === ' ') setShowPassword((v) => !v);
                  }}
                />
              </div>
            </div>

            <div className="form-footer-top">
              <span />
              <Link to="/mot-de-passe-oublie">Mot de passe oublié ?</Link>
            </div>

            <button type="submit" className="submit-btn" disabled={busy}>
              {busy ? 'Connexion…' : 'Se connecter'}
            </button>

            <div className="auth-divider">OU</div>

            <div className="auth-footer">
              Pas encore de compte ? <Link to="/inscription">Créer un compte</Link>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
