import { useAuth } from './auth.jsx';

/**
 * Une seule source de vérité pour les droits de chaque visiteur.
 * - visiteur anonyme : lecture seule, CTA de connexion sur les actions
 * - étudiant connecté : alertes, candidatures, vie de la communauté
 * - entreprise connectée : profil et offres de sa propre entreprise, communauté
 */
export function useAccess() {
  const { isAuthenticated, userType } = useAuth();
  const isStudent = isAuthenticated && userType === 'etudiant';
  const isEnterprise = isAuthenticated && userType === 'entreprise';

  const loginUrl = (path = '/') =>
    `/connexion?redirect_url=${encodeURIComponent(path)}`;

  return {
    isAuthenticated,
    isStudent,
    isEnterprise,
    userType,
    loginUrl,

    // Lecture publique : aucune restriction.
    canBrowseOffers: true,
    canReadCommunity: true,

    // Actions réservées aux membres connectés.
    canPublish: isAuthenticated,
    canReply: isAuthenticated,
    canManageAccount: isAuthenticated,

    // Actions propres à chaque rôle.
    canCreateAlert: isStudent,
    canApply: isStudent,
    canManageOffers: isEnterprise,
  };
}
