import { Link } from 'react-router-dom';
import { useAuth } from '../lib/auth.jsx';

/**
 * Remplace une action protégée par un message clair et un lien de connexion
 * qui ramène l'utilisateur sur la page où il se trouvait.
 */
export default function AccessGate({
  allowed,
  title,
  description,
  loginUrl,
  children,
  compact = false,
}) {
  const { isAuthenticated } = useAuth();

  if (allowed) return children;

  return (
    <div className={`access-gate reveal${compact ? ' is-compact' : ''}`}>
      <span className="access-gate-icon" aria-hidden="true">
        <i className="fas fa-lock" />
      </span>
      <div className="access-gate-body">
        <h3>{title}</h3>
        {description && <p>{description}</p>}
      </div>
      {!isAuthenticated && (
        <div className="access-gate-actions">
          <Link to={loginUrl} className="btn btn-primary">
            Se connecter <i className="fas fa-arrow-right" aria-hidden="true" />
          </Link>
          <Link to="/inscription" className="btn btn-secondary">
            Créer un compte
          </Link>
        </div>
      )}
    </div>
  );
}
