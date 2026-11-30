import { useCallback, useEffect, useState } from 'react';

import { Link } from 'react-router-dom';
import { api } from '../lib/api.js';

const EMPTY_PROFILE = {
  nom: '',
  prenom: '',
  email: '',
  phone_number: '',
  date_naissance: '',
  niveau_etude: '',
  company: '',
  logo_url: '',
  website_link: '',
  creation_year: '',
  description: '',
};

const EMPTY_ALERT = {
  nom: '',
  mots_cles: '',
  type_offre: '',
  secteur: '',
  lieu: '',
};

const ALERT_TYPES = ['Stage', 'Emploi', 'Alternance', 'Formation'];

const PHOTO_MAX_SIZE = 5 * 1024 * 1024;
const PHOTO_ACCEPT = 'image/jpeg,image/png,image/webp,image/gif';

function formatShortDate(value) {
  if (!value) return '—';
  const match = String(value).match(/^(\d{4})-(\d{2})-(\d{2})/);
  return match ? `${match[3]}/${match[2]}/${match[1]}` : String(value);
}

export default function AccountModal({
  open,
  onClose,
  onLogout,
  onProfileUpdated,
  userType,
  displayName,
}) {
  const isStudent = userType === 'etudiant';
  const [tab, setTab] = useState('profil');
  const [profile, setProfile] = useState(EMPTY_PROFILE);
  const [profileLoading, setProfileLoading] = useState(false);
  const [saving, setSaving] = useState(false);
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [feedback, setFeedback] = useState(null);

  const [photoFile, setPhotoFile] = useState(null);
  const [photoPreview, setPhotoPreview] = useState(null);
  const [photoError, setPhotoError] = useState('');
  const [removePhoto, setRemovePhoto] = useState(false);

  const [alerts, setAlerts] = useState([]);
  const [alertsLoading, setAlertsLoading] = useState(false);
  const [alertBusy, setAlertBusy] = useState(null);
  const [alertForm, setAlertForm] = useState(EMPTY_ALERT);
  const [alertFeedback, setAlertFeedback] = useState(null);

  const profilePath = isStudent ? '/etudiant/profile/' : '/entreprise/profile/';

  // Libère l'URL temporaire dès qu'une nouvelle photo est choisie ou à la fermeture.
  useEffect(
    () => () => {
      if (photoPreview) URL.revokeObjectURL(photoPreview);
    },
    [photoPreview],
  );

  const loadProfile = useCallback(async () => {
    setProfileLoading(true);
    setPhotoFile(null);
    setPhotoError('');
    setRemovePhoto(false);
    setPhotoPreview(null);
    try {
      const data = await api.get(profilePath);
      setProfile({ ...EMPTY_PROFILE, ...data });
    } catch (error) {
      setFeedback({ text: error.message || 'Profil indisponible.', error: true });
    } finally {
      setProfileLoading(false);
    }
  }, [profilePath]);

  const loadAlerts = useCallback(async () => {
    setAlertsLoading(true);
    try {
      const data = await api.get('/alertes/');
      setAlerts(Array.isArray(data) ? data : []);
    } catch (error) {
      setAlertFeedback({ text: error.message || 'Alertes indisponibles.', error: true });
    } finally {
      setAlertsLoading(false);
    }
  }, []);

  useEffect(() => {
    if (!open) return;
    setTab('profil');
    setFeedback(null);
    setPassword('');
    setPasswordConfirm('');
    loadProfile();
  }, [open, loadProfile]);

  useEffect(() => {
    if (open && tab === 'alertes' && isStudent) loadAlerts();
  }, [open, tab, isStudent, loadAlerts]);

  const updateField = (field) => (event) =>
    setProfile((current) => ({ ...current, [field]: event.target.value }));

  const updateAlertField = (field) => (event) =>
    setAlertForm((current) => ({ ...current, [field]: event.target.value }));

  const handlePhotoChange = (event) => {
    const file = event.target.files?.[0];
    event.target.value = '';
    setPhotoError('');
    if (!file) return;

    if (!PHOTO_ACCEPT.split(',').includes(file.type)) {
      setPhotoError('Choisissez une image JPG, PNG, WebP ou GIF.');
      return;
    }
    if (file.size > PHOTO_MAX_SIZE) {
      setPhotoError('L’image ne doit pas dépasser 5 Mo.');
      return;
    }

    setPhotoFile(file);
    setRemovePhoto(false);
    setPhotoPreview(URL.createObjectURL(file));
  };

  const handlePhotoRemove = () => {
    setPhotoFile(null);
    setPhotoError('');
    setRemovePhoto(true);
    setPhotoPreview(null);
  };

  const handleProfileSubmit = async (event) => {
    event.preventDefault();
    setFeedback(null);

    if (isStudent && password && password !== passwordConfirm) {
      setFeedback({ text: 'Les deux mots de passe ne correspondent pas.', error: true });
      return;
    }

    setSaving(true);
    try {
      const payload = isStudent
        ? {
            nom: profile.nom,
            prenom: profile.prenom,
            email: profile.email,
            phone_number: profile.phone_number,
            date_naissance: profile.date_naissance || null,
            niveau_etude: profile.niveau_etude,
            ...(password ? { mot_de_passe: password } : {}),
          }
        : {
            company: profile.company,
            phone_number: profile.phone_number,
            logo_url: profile.logo_url,
            website_link: profile.website_link,
            creation_year: profile.creation_year || null,
            description: profile.description,
          };

      const formData = new FormData();
      Object.entries(payload).forEach(([key, value]) => {
        formData.append(key, value === null || value === undefined ? '' : String(value));
      });
      if (photoFile) formData.append('photo_profil', photoFile);
      if (removePhoto) formData.append('remove_photo', 'true');

      const updated = await api.put(profilePath, formData);
      setProfile((current) => ({ ...current, ...updated }));
      onProfileUpdated?.(updated);
      setPassword('');
      setPasswordConfirm('');
      if (photoFile) setPhotoPreview(updated.photo_profil || null);
      setPhotoFile(null);
      setRemovePhoto(false);
      setFeedback({ text: 'Vos informations ont été enregistrées.', error: false });
    } catch (error) {
      setFeedback({ text: error.message || 'Enregistrement impossible.', error: true });
    } finally {
      setSaving(false);
    }
  };

  const toggleAlert = async (alert) => {
    setAlertBusy(alert.id);
    setAlertFeedback(null);
    try {
      const updated = await api.patch(`/alertes/${alert.id}/`, {
        est_active: !alert.est_active,
      });
      setAlerts((current) =>
        current.map((item) => (item.id === alert.id ? { ...item, ...updated } : item)),
      );
    } catch (error) {
      setAlertFeedback({ text: error.message || 'Mise à jour impossible.', error: true });
    } finally {
      setAlertBusy(null);
    }
  };

  const deleteAlert = async (id) => {
    if (!window.confirm('Supprimer cette alerte ?')) return;
    setAlertBusy(id);
    setAlertFeedback(null);
    try {
      await api.delete(`/alertes/${id}/`);
      setAlerts((current) => current.filter((item) => item.id !== id));
    } catch (error) {
      setAlertFeedback({ text: error.message || 'Suppression impossible.', error: true });
    } finally {
      setAlertBusy(null);
    }
  };

  const createAlert = async (event) => {
    event.preventDefault();
    setAlertBusy('new');
    setAlertFeedback(null);
    try {
      const created = await api.post('/alertes/', alertForm);
      setAlerts((current) => [created, ...current]);
      setAlertForm(EMPTY_ALERT);
      setAlertFeedback({ text: 'Alerte créée avec succès.', error: false });
    } catch (error) {
      setAlertFeedback({ text: error.message || 'Création impossible.', error: true });
    } finally {
      setAlertBusy(null);
    }
  };

  const photoSrc = photoPreview || (!removePhoto ? profile.photo_profil : null);

  return (
    <div
      className={`modal-overlay offer-detail-modal${open ? ' visible' : ''}`}
      role="dialog"
      aria-modal="true"
      aria-label="Mon espace personnel"
      aria-hidden={open ? 'false' : 'true'}
      onClick={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div className="offer-detail-panel dashboard-panel account-panel" role="document">
        <button
          type="button"
          className="offer-detail-close"
          aria-label="Fermer mon espace"
          onClick={onClose}
        >
          <i className="fas fa-times" />
        </button>

        <div className="dashboard-header">
          <span className="dashboard-avatar">
            {photoSrc ? (
              <img src={photoSrc} alt="Votre photo de profil" />
            ) : (
              <i className="fas fa-user-circle" aria-hidden="true" />
            )}
          </span>
          <div>
            <h2>Mon espace</h2>
            <p>
              {displayName} · {isStudent ? 'Étudiant' : 'Entreprise'}
            </p>
          </div>
        </div>

        <div className="account-tabs" role="tablist" aria-label="Sections de mon espace">
          <button
            type="button"
            role="tab"
            aria-selected={tab === 'profil'}
            className={tab === 'profil' ? 'is-active' : ''}
            onClick={() => setTab('profil')}
          >
            <i className="fas fa-user" aria-hidden="true" /> Informations
          </button>
          {isStudent && (
            <button
              type="button"
              role="tab"
              aria-selected={tab === 'alertes'}
              className={tab === 'alertes' ? 'is-active' : ''}
              onClick={() => setTab('alertes')}
            >
              <i className="fas fa-bell" aria-hidden="true" /> Alertes & préférences
            </button>
          )}
        </div>

        {tab === 'profil' && (
          <form className="account-form" onSubmit={handleProfileSubmit}>
            {profileLoading && <p className="account-loading">Chargement du profil…</p>}

            {!profileLoading && (
              <div className="account-photo">
                <span className="account-photo-preview" aria-hidden="true">
                  {photoSrc ? (
                    <img src={photoSrc} alt="" />
                  ) : (
                    <i className="fas fa-user-circle" />
                  )}
                </span>
                <div className="account-photo-body">
                  <p className="dashboard-section-title">Photo de profil</p>
                  <p className="account-photo-hint">JPG, PNG, WebP ou GIF · 5 Mo maximum.</p>
                  <div className="account-photo-actions">
                    <label className="btn btn-outline account-photo-upload">
                      <i className="fas fa-camera" aria-hidden="true" /> Choisir une photo
                      <input
                        type="file"
                        accept={PHOTO_ACCEPT}
                        onChange={handlePhotoChange}
                        aria-label="Choisir une photo de profil"
                      />
                    </label>
                    {photoSrc && (
                      <button
                        type="button"
                        className="account-photo-remove"
                        onClick={handlePhotoRemove}
                      >
                        <i className="fas fa-trash" aria-hidden="true" /> Supprimer
                      </button>
                    )}
                  </div>
                  {photoError && (
                    <p className="account-photo-error" role="alert">
                      {photoError}
                    </p>
                  )}
                </div>
              </div>
            )}

            {!profileLoading && isStudent && (
              <>
                <div className="account-form-grid">
                  <label>
                    <span>Prénom</span>
                    <input
                      type="text"
                      value={profile.prenom}
                      onChange={updateField('prenom')}
                      required
                    />
                  </label>
                  <label>
                    <span>Nom</span>
                    <input
                      type="text"
                      value={profile.nom}
                      onChange={updateField('nom')}
                      required
                    />
                  </label>
                  <label>
                    <span>Adresse email</span>
                    <input
                      type="email"
                      value={profile.email}
                      onChange={updateField('email')}
                      required
                    />
                  </label>
                  <label>
                    <span>Téléphone</span>
                    <input
                      type="tel"
                      placeholder="+237 6XX XXX XXX"
                      value={profile.phone_number}
                      onChange={updateField('phone_number')}
                    />
                  </label>
                  <label>
                    <span>Date de naissance</span>
                    <input
                      type="date"
                      value={profile.date_naissance}
                      onChange={updateField('date_naissance')}
                    />
                  </label>
                  <label className="account-form-full">
                    <span>Niveau d'étude</span>
                    <input
                      type="text"
                      placeholder="Ex : Licence 3 Informatique"
                      value={profile.niveau_etude}
                      onChange={updateField('niveau_etude')}
                    />
                  </label>
                </div>

                <fieldset className="account-password">
                  <legend>Modifier le mot de passe (facultatif)</legend>
                  <div className="account-form-grid">
                    <label>
                      <span>Nouveau mot de passe</span>
                      <input
                        type="password"
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        autoComplete="new-password"
                      />
                    </label>
                    <label>
                      <span>Confirmation</span>
                      <input
                        type="password"
                        value={passwordConfirm}
                        onChange={(event) => setPasswordConfirm(event.target.value)}
                        autoComplete="new-password"
                      />
                    </label>
                  </div>
                </fieldset>
              </>
            )}

            {!profileLoading && !isStudent && (
              <div className="account-form-grid">
                <label className="account-form-full">
                  <span>Nom de l'entreprise</span>
                  <input
                    type="text"
                    value={profile.company}
                    onChange={updateField('company')}
                    required
                  />
                </label>
                <label className="account-form-full">
                  <span>Adresse email (non modifiable)</span>
                  <input type="email" value={profile.email} readOnly disabled />
                </label>
                <label className="account-form-full">
                  <span>Téléphone</span>
                  <input
                    type="tel"
                    placeholder="+237 6XX XXX XXX"
                    value={profile.phone_number}
                    onChange={updateField('phone_number')}
                  />
                </label>
                <label>
                  <span>Site web</span>
                  <input
                    type="url"
                    placeholder="https://..."
                    value={profile.website_link}
                    onChange={updateField('website_link')}
                  />
                </label>
                <label>
                  <span>Année de création</span>
                  <input
                    type="number"
                    min="1800"
                    max="2100"
                    value={profile.creation_year}
                    onChange={updateField('creation_year')}
                  />
                </label>
                <label className="account-form-full">
                  <span>Logo (URL)</span>
                  <input
                    type="url"
                    placeholder="https://..."
                    value={profile.logo_url}
                    onChange={updateField('logo_url')}
                  />
                </label>
                <label className="account-form-full">
                  <span>Description</span>
                  <textarea
                    rows="3"
                    value={profile.description}
                    onChange={updateField('description')}
                  />
                </label>
              </div>
            )}

            {feedback && (
              <p className={`account-feedback${feedback.error ? ' is-error' : ''}`} role="status">
                {feedback.text}
              </p>
            )}

            <div className="account-form-actions">
              <button type="submit" className="btn btn-primary" disabled={saving || profileLoading}>
                <i className="fas fa-floppy-disk" aria-hidden="true" />
                {saving ? 'Enregistrement…' : 'Enregistrer les modifications'}
              </button>
            </div>
          </form>
        )}

        {tab === 'alertes' && isStudent && (
          <div className="account-alerts">
            {alertsLoading && <p className="account-loading">Chargement des alertes…</p>}

            <div className="account-alerts-list">
              {!alertsLoading && alerts.length === 0 && (
                <p className="account-empty-alerts">
                  Vous n'avez pas encore d'alerte. Créez-en une ci-dessous pour être prévenu des
                  nouvelles offres.
                </p>
              )}
              {alerts.map((alert) => (
                <div
                  className={`account-alert${alert.est_active ? '' : ' is-paused'}`}
                  key={alert.id}
                >
                  <div className="account-alert-info">
                    <strong>{alert.nom}</strong>
                    <small>
                      {[alert.mots_cles, alert.type_offre, alert.secteur, alert.lieu]
                        .filter(Boolean)
                        .join(' · ') || 'Toutes les offres'}
                    </small>
                    <small>Dernière notification : {formatShortDate(alert.derniere_notification)}</small>
                  </div>
                  <div className="account-alert-actions">
                    <button
                      type="button"
                      className={`account-alert-toggle${alert.est_active ? ' is-on' : ''}`}
                      onClick={() => toggleAlert(alert)}
                      disabled={alertBusy === alert.id}
                      aria-pressed={Boolean(alert.est_active)}
                      aria-label={alert.est_active ? 'Mettre en pause' : 'Réactiver'}
                    >
                      <i className="fas fa-power-off" aria-hidden="true" />
                      {alert.est_active ? 'Active' : 'En pause'}
                    </button>
                    <button
                      type="button"
                      className="account-alert-delete"
                      onClick={() => deleteAlert(alert.id)}
                      disabled={alertBusy === alert.id}
                      aria-label={`Supprimer l'alerte ${alert.nom}`}
                    >
                      <i className="fas fa-trash" aria-hidden="true" />
                    </button>
                  </div>
                </div>
              ))}
            </div>

            <form className="account-alert-form" onSubmit={createAlert}>
              <p className="dashboard-section-title">Nouvelle alerte</p>
              <div className="account-form-grid">
                <label>
                  <span>Nom</span>
                  <input
                    type="text"
                    placeholder="Ex : Stage info à Douala"
                    value={alertForm.nom}
                    onChange={updateAlertField('nom')}
                    required
                  />
                </label>
                <label>
                  <span>Mots-clés</span>
                  <input
                    type="text"
                    placeholder="django, python"
                    value={alertForm.mots_cles}
                    onChange={updateAlertField('mots_cles')}
                  />
                </label>
                <label>
                  <span>Type de contrat</span>
                  <select value={alertForm.type_offre} onChange={updateAlertField('type_offre')}>
                    <option value="">Tous</option>
                    {ALERT_TYPES.map((type) => (
                      <option value={type} key={type}>
                        {type}
                      </option>
                    ))}
                  </select>
                </label>
                <label>
                  <span>Secteur</span>
                  <input
                    type="text"
                    placeholder="Informatique"
                    value={alertForm.secteur}
                    onChange={updateAlertField('secteur')}
                  />
                </label>
                <label className="account-form-full">
                  <span>Localisation</span>
                  <input
                    type="text"
                    placeholder="Douala, Remote"
                    value={alertForm.lieu}
                    onChange={updateAlertField('lieu')}
                  />
                </label>
              </div>
              {alertFeedback && (
                <p className={`account-feedback${alertFeedback.error ? ' is-error' : ''}`} role="status">
                  {alertFeedback.text}
                </p>
              )}
              <div className="account-form-actions">
                <button type="submit" className="btn btn-primary" disabled={alertBusy === 'new'}>
                  <i className="fas fa-plus" aria-hidden="true" />
                  {alertBusy === 'new' ? 'Création…' : 'Créer l’alerte'}
                </button>
              </div>
            </form>
          </div>
        )}

        <p className="dashboard-section-title">Accès rapide</p>
        <div className="dashboard-links">
          <Link to="/offres" className="dashboard-link" onClick={onClose}>
            <i className="fas fa-briefcase" aria-hidden="true" />
            <span>Voir les offres</span>
            <i className="fas fa-arrow-right dashboard-link-arrow" aria-hidden="true" />
          </Link>
          <Link to="/communaute" className="dashboard-link" onClick={onClose}>
            <i className="fas fa-comments" aria-hidden="true" />
            <span>Communauté</span>
            <i className="fas fa-arrow-right dashboard-link-arrow" aria-hidden="true" />
          </Link>
          <Link to="/entreprises" className="dashboard-link" onClick={onClose}>
            <i className="fas fa-building" aria-hidden="true" />
            <span>Entreprises</span>
            <i className="fas fa-arrow-right dashboard-link-arrow" aria-hidden="true" />
          </Link>
        </div>

        <div className="dashboard-footer">
          <button type="button" className="dashboard-logout" onClick={onLogout}>
            <i className="fas fa-right-from-bracket" aria-hidden="true" />
            <span>Déconnexion</span>
          </button>
        </div>
      </div>
    </div>
  );
}
