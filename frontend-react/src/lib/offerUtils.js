// Une offre est considérée comme une nouvelle arrivée pendant 7 jours.
// On privilégie la date de publication, puis la date d'ajout sur la plateforme.
export const NEW_OFFER_DAYS = 7;

export function getOfferFreshness(offer) {
  const value = offer?.date_publication || offer?.date_creation;
  const match = String(value || '').match(/^(\d{4})-(\d{2})-(\d{2})/);
  if (!match) return 'old';

  const published = Date.UTC(Number(match[1]), Number(match[2]) - 1, Number(match[3]));
  const today = new Date();
  const todayUtc = Date.UTC(today.getFullYear(), today.getMonth(), today.getDate());
  const days = Math.round((todayUtc - published) / 86_400_000);

  if (days < 0) return 'new'; // dates décalées ou futures : fraîchement arrivée
  return days <= NEW_OFFER_DAYS ? 'new' : 'old';
}

export function freshnessLabel(freshness) {
  return freshness === 'new' ? 'Nouvelle' : 'Ancienne';
}
