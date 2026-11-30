import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { api } from '../lib/api.js';

const DIAL_CODES = [
  { value: '+237', label: '🇨🇲 +237' },
  { value: '+33', label: '🇫🇷 +33' },
  { value: '+1', label: '🇺🇸 +1' },
  { value: '+44', label: '🇬🇧 +44' },
  { value: '+226', label: '🇧🇫 +226' },
  { value: '+221', label: '🇸🇳 +221' },
];

const COMPANY_SIZES = ['1-10', '11-50', '51-200', '201-500', '500+'];
const INDUSTRIES = [
  'Informatique',
  'Marketing',
  'Finance',
  'Santé',
  'Éducation',
  'Conseil',
  'Industrie',
  'Autre',
];
const HEAR_ABOUT = [
  'Recherche Google',
  'LinkedIn',
  'Réseaux sociaux',
  'Un ami / un collègue',
  'Université / école',
  'Autre',
];

const STUDENT_INITIAL = {
  email: '',
  prenom: '',
  nom: '',
  dialCode: '+237',
  phone: '',
  mot_de_passe: '',
};

const COMPANY_INITIAL = {
  firstName: '',
  lastName: '',
  email: '',
  dialCode: '+237',
  phone: '',
  jobTitle: '',
  company: '',
  companySize: '',
  industry: '',
  howDidYouHear: '',
  mot_de_passe: '',
};

function Field({ id, label, name, value, onChange, type = 'text', placeholder, required, autoComplete }) {
  return (
    <div className="form-group">
      <label htmlFor={id}>{label}</label>
      <input
        id={id}
        name={name}
        type={type}
        placeholder={placeholder}
        value={value}
        onChange={onChange}
        autoComplete={autoComplete}
        required={required}
      />
    </div>
  );
}

function SelectField({ id, label, name, value, onChange, options, placeholder, required }) {
  return (
    <div className="form-group">
      <label htmlFor={id}>{label}</label>
      <select id={id} name={name} value={value} onChange={onChange} required={required}>
        <option value="">{placeholder}</option>
        {options.map((option) => {
          const item = typeof option === 'string' ? { value: option, label: option } : option;
          return (
            <option value={item.value} key={item.value}>
              {item.label}
            </option>
          );
        })}
      </select>
    </div>
  );
}

function PhoneField({ form, onChange }) {
  return (
    <div className="form-group">
      <label htmlFor="inscription-phone">Numéro de téléphone</label>
      <div className="phone-input">
        <select
          name="dialCode"
          value={form.dialCode}
          onChange={onChange}
          aria-label="Indicatif téléphonique"
        >
          {DIAL_CODES.map((code) => (
            <option value={code.value} key={code.value}>
              {code.label}
            </option>
          ))}
        </select>
        <input
          id="inscription-phone"
          name="phone"
          type="tel"
          inputMode="tel"
          placeholder="6XX XXX XXX"
          value={form.phone}
          onChange={onChange}
          autoComplete="tel-national"
          required
        />
      </div>
      <small className="field-hint">Utile pour vous contacter à propos de votre candidature.</small>
    </div>
  );
}

function PasswordField({ form, onChange, showPassword, onToggle }) {
  return (
    <div className="form-group password-group">
      <label htmlFor="inscription-password">Mot de passe</label>
      <div className="password-input-wrap">
        <input
          id="inscription-password"
          name="mot_de_passe"
          type={showPassword ? 'text' : 'password'}
          placeholder="••••••••"
          value={form.mot_de_passe}
          onChange={onChange}
          autoComplete="new-password"
          required
          minLength="6"
        />
        <i
          className={`fas ${showPassword ? 'fa-eye' : 'fa-eye-slash'} toggle-password`}
          role="button"
          tabIndex={0}
          aria-label={showPassword ? 'Masquer le mot de passe' : 'Afficher le mot de passe'}
          onClick={onToggle}
          onKeyDown={(event) => {
            if (event.key === 'Enter' || event.key === ' ') onToggle();
          }}
        />
      </div>
    </div>
  );
}

export default function Inscription() {
  const navigate = useNavigate();
  const [role, setRole] = useState('etudiant');
  const [student, setStudent] = useState(STUDENT_INITIAL);
  const [company, setCompany] = useState(COMPANY_INITIAL);
  const [showPassword, setShowPassword] = useState(false);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState(null);

  useEffect(() => {
    document.title = 'Inscription - Stage Up';
    return () => {
      document.title = 'Stage Up — Connecter les talents aux opportunités';
    };
  }, []);

  const makeChange = (setter) => (event) => {
    const { name, value } = event.target;
    setter((current) => ({ ...current, [name]: value }));
  };
  const changeStudent = makeChange(setStudent);
  const changeCompany = makeChange(setCompany);

  const switchRole = (nextRole) => {
    setRole(nextRole);
    setMessage(null);
    setShowPassword(false);
  };

  const handleSubmit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setMessage(null);
    try {
      const isStudent = role === 'etudiant';
      const payload = isStudent ? student : company;
      const data = await api.post(
        isStudent ? '/register/etudiant/' : '/register/entreprise/',
        payload,
      );

      if (isStudent) {
        setMessage({ type: 'success', text: data.message || 'Compte créé avec succès !' });
        setStudent(STUDENT_INITIAL);
        setTimeout(() => navigate('/connexion'), 1200);
        return;
      }

      setMessage({
        type: 'success',
        text: data.message || 'Votre demande a bien été enregistrée. Nous vous contacterons après validation.',
      });
      setBusy(false);
    } catch (error) {
      setMessage({
        type: 'error',
        text: error.message || 'Une erreur est survenue lors de l’inscription.',
      });
      setBusy(false);
    }
  };

  const isStudent = role === 'etudiant';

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
            <h1>Créer un compte</h1>
            <p>
              {isStudent
                ? 'Trouvez le stage ou l’emploi qui vous correspond.'
                : 'Publiez vos offres et rencontrez les meilleurs talents.'}
            </p>
          </div>

          <div className="registration-tabs" role="tablist" aria-label="Type de compte">
            <button
              type="button"
              role="tab"
              aria-selected={isStudent}
              className={isStudent ? 'is-active' : ''}
              onClick={() => switchRole('etudiant')}
            >
              <i className="fas fa-user-graduate" aria-hidden="true" /> Étudiant
            </button>
            <button
              type="button"
              role="tab"
              aria-selected={!isStudent}
              className={!isStudent ? 'is-active' : ''}
              onClick={() => switchRole('entreprise')}
            >
              <i className="fas fa-building" aria-hidden="true" /> Entreprise
            </button>
          </div>

          {message && <p className={`auth-message ${message.type}`}>{message.text}</p>}

          <form className="registration-form" onSubmit={handleSubmit}>
            {isStudent ? (
              <>
                <div className="form-grid">
                  <Field
                    id="prenom"
                    label="Prénom"
                    name="prenom"
                    placeholder="Jean"
                    value={student.prenom}
                    onChange={changeStudent}
                    autoComplete="given-name"
                    required
                  />
                  <Field
                    id="nom"
                    label="Nom"
                    name="nom"
                    placeholder="Dupont"
                    value={student.nom}
                    onChange={changeStudent}
                    autoComplete="family-name"
                    required
                  />
                </div>

                <Field
                  id="inscription-email"
                  label="Adresse email"
                  name="email"
                  type="email"
                  placeholder="vous@exemple.com"
                  value={student.email}
                  onChange={changeStudent}
                  autoComplete="email"
                  required
                />

                <PhoneField form={student} onChange={changeStudent} />

                <PasswordField
                  form={student}
                  onChange={changeStudent}
                  showPassword={showPassword}
                  onToggle={() => setShowPassword((visible) => !visible)}
                />
              </>
            ) : (
              <>
                <div className="form-section-label">Contact</div>
                <div className="form-grid">
                  <Field
                    id="company-firstname"
                    label="Prénom"
                    name="firstName"
                    placeholder="Marie"
                    value={company.firstName}
                    onChange={changeCompany}
                    autoComplete="given-name"
                    required
                  />
                  <Field
                    id="company-lastname"
                    label="Nom"
                    name="lastName"
                    placeholder="Martin"
                    value={company.lastName}
                    onChange={changeCompany}
                    autoComplete="family-name"
                    required
                  />
                </div>

                <div className="form-grid">
                  <Field
                    id="company-email"
                    label="Email professionnel"
                    name="email"
                    type="email"
                    placeholder="rh@entreprise.com"
                    value={company.email}
                    onChange={changeCompany}
                    autoComplete="email"
                    required
                  />
                  <Field
                    id="company-jobtitle"
                    label="Votre fonction"
                    name="jobTitle"
                    placeholder="Responsable RH"
                    value={company.jobTitle}
                    onChange={changeCompany}
                    autoComplete="organization-title"
                    required
                  />
                </div>

                <PhoneField form={company} onChange={changeCompany} />

                <div className="form-section-label">Entreprise</div>
                <Field
                  id="company-name"
                  label="Nom de l’entreprise"
                  name="company"
                  placeholder="Ex : Tech Cameroun"
                  value={company.company}
                  onChange={changeCompany}
                  autoComplete="organization"
                  required
                />

                <div className="form-grid">
                  <SelectField
                    id="company-size"
                    label="Taille de l’entreprise"
                    name="companySize"
                    placeholder="Choisir une taille"
                    options={COMPANY_SIZES}
                    value={company.companySize}
                    onChange={changeCompany}
                    required
                  />
                  <SelectField
                    id="company-industry"
                    label="Secteur d’activité"
                    name="industry"
                    placeholder="Choisir un secteur"
                    options={INDUSTRIES}
                    value={company.industry}
                    onChange={changeCompany}
                    required
                  />
                </div>

                <SelectField
                  id="company-hear"
                  label="Comment nous avez-vous connu ?"
                  name="howDidYouHear"
                  placeholder="Choisir une réponse"
                  options={HEAR_ABOUT}
                  value={company.howDidYouHear}
                  onChange={changeCompany}
                />

                <div className="form-section-label">Sécurité</div>
                <PasswordField
                  form={company}
                  onChange={changeCompany}
                  showPassword={showPassword}
                  onToggle={() => setShowPassword((visible) => !visible)}
                />
              </>
            )}

            <button type="submit" className="submit-btn" disabled={busy}>
              {busy
                ? 'Création…'
                : isStudent
                  ? 'Créer mon compte'
                  : 'Demander un compte entreprise'}
            </button>

            <div className="auth-divider">OU</div>

            <div className="auth-footer">
              Vous avez déjà un compte ? <Link to="/connexion">Se connecter</Link>
            </div>
          </form>
        </div>
      </div>
    </div>
  );
}
