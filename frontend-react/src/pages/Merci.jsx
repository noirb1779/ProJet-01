import { useEffect } from 'react';
import { Link } from 'react-router-dom';
import { useAccess } from '../lib/access.js';

export default function Merci() {
  const { isAuthenticated } = useAccess();

  useEffect(() => {
    document.title = 'Inscription validée - Stage Up';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  return (
    <div className="success-container reveal">
      <div className="success-icon">
        <i className="fas fa-check" />
      </div>
      <h1>Merci !</h1>
      <p className="subtitle">
        Vos informations ont été soumises avec succès. Notre équipe examinera votre inscription
        et vous contactera très bientôt.
      </p>
      <div className="check-items">
        <div className="check-item">
          <i className="fas fa-check" /> Inscription enregistrée
        </div>
        <div className="check-item">
          <i className="fas fa-check" /> Vérification en cours
        </div>
        <div className="check-item">
          <i className="fas fa-check" /> Vous serez contacté bientôt
        </div>
      </div>
      <div className="action-buttons">
        <Link to="/" className="btn btn-primary">
          Retour à l'accueil
        </Link>
        {!isAuthenticated && (
          <Link to="/connexion" className="btn btn-secondary">
            Se connecter
          </Link>
        )}
      </div>
    </div>
  );
}
