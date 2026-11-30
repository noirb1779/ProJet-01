import { useEffect } from 'react';
import { Link } from 'react-router-dom';

const CONTENT = {
  'mot-de-passe-oublie': {
    title: 'Mot de passe oublié',
    text: "Contactez l'équipe Stage Up pour réinitialiser votre accès. Cette fonctionnalité sera bientôt disponible directement depuis l'application.",
  },
  'a-propos': {
    title: 'À propos',
    text: "Stage Up connecte les talents africains aux opportunités de stage, d'alternance et d'emploi.",
  },
  conditions: {
    title: "Conditions d'utilisation",
    text: "L'utilisation de la plateforme est soumise au respect des règles de la communauté et des lois en vigueur.",
  },
  confidentialite: {
    title: 'Politique de confidentialité',
    text: 'Vos données personnelles sont utilisées uniquement pour la mise en relation avec les entreprises partenaires.',
  },
};

export default function Info({ topic }) {
  const content = CONTENT[topic] || CONTENT['a-propos'];

  useEffect(() => {
    document.title = `${content.title} - Stage Up`;
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, [content.title]);

  return (
    <section className="content-section">
      <div className="content-container">
        <div className="community-panel reveal">
          <h1>{content.title}</h1>
          <p style={{ whiteSpace: 'pre-line' }}>{content.text}</p>
          <p style={{ marginTop: 24 }}>
            <Link to="/" className="btn btn-primary">
              Retour à l'accueil
            </Link>
          </p>
        </div>
      </div>
    </section>
  );
}
