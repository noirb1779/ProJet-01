import { useEffect, useRef, useState } from 'react';
import { Link, NavLink, Outlet, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../lib/auth.jsx';
import { useScrollReveal } from '../lib/useScrollReveal.js';
import AccountModal from './AccountModal.jsx';

const NAV_LINKS = [
  { to: '/entreprises', label: 'Entreprises' },
  { to: '/offres', label: 'Offres' },
  { to: '/communaute', label: 'Communauté' },
  { to: '/coach', label: 'Coach' },
];

export default function Layout() {
  const { isAuthenticated, user, userType, logout, updateUser } = useAuth();
  const [mobileOpen, setMobileOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [dashboardOpen, setDashboardOpen] = useState(false);
  const [dockHidden, setDockHidden] = useState(false);
  const [showBackToTop, setShowBackToTop] = useState(false);
  const [quickSearch, setQuickSearch] = useState('');
  const [theme, setTheme] = useState(() => {
    const saved = localStorage.getItem('stageup-theme');
    if (saved === 'light' || saved === 'dark') return saved;
    return window.matchMedia?.('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
  });
  const location = useLocation();
  const navigate = useNavigate();
  const pageRef = useRef(null);
  const footerRef = useRef(null);

  useScrollReveal(pageRef, location.pathname);
  useScrollReveal(footerRef, location.pathname);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    localStorage.setItem('stageup-theme', theme);
  }, [theme]);

  useEffect(() => {
    setMobileOpen(false);
    setNotificationsOpen(false);
    setDashboardOpen(false);
    setDockHidden(false);
    setShowBackToTop(false);
    window.scrollTo(0, 0);
  }, [location.pathname]);

  useEffect(() => {
    if (mobileOpen || notificationsOpen || dashboardOpen) setDockHidden(false);
  }, [mobileOpen, notificationsOpen, dashboardOpen]);

  useEffect(() => {
    let previousY = window.scrollY;
    let frame = 0;

    const onScroll = () => {
      if (frame) return;
      frame = window.requestAnimationFrame(() => {
        const currentY = window.scrollY;
        const delta = currentY - previousY;

        setShowBackToTop(currentY > 600);

        if (mobileOpen || notificationsOpen || dashboardOpen || currentY < 100) {
          setDockHidden(false);
        } else if (delta > 4) {
          setDockHidden(true);
        } else if (delta < -4) {
          setDockHidden(false);
        }

        previousY = currentY;
        frame = 0;
      });
    };

    window.addEventListener('scroll', onScroll, { passive: true });
    return () => {
      window.removeEventListener('scroll', onScroll);
      if (frame) window.cancelAnimationFrame(frame);
    };
  }, [mobileOpen, notificationsOpen, dashboardOpen]);

  useEffect(() => {
    if (!dashboardOpen) return undefined;
    const onKeyDown = (event) => {
      if (event.key === 'Escape') setDashboardOpen(false);
    };
    document.addEventListener('keydown', onKeyDown);
    document.body.classList.add('modal-open');
    return () => {
      document.removeEventListener('keydown', onKeyDown);
      document.body.classList.remove('modal-open');
    };
  }, [dashboardOpen]);

  const displayName =
    user?.company ||
    [user?.prenom, user?.nom].filter(Boolean).join(' ') ||
    (userType === 'entreprise' ? 'Entreprise' : 'Membre');

  const handleQuickSearch = (event) => {
    event.preventDefault();
    const keyword = quickSearch.trim();
    navigate(keyword ? `/offres?q=${encodeURIComponent(keyword)}` : '/offres');
    setQuickSearch('');
    setMobileOpen(false);
  };

  return (
    <>
      <header className={`floating-dock${dockHidden ? ' is-hidden' : ''}`}>
        <div className="dock-container">
          <div className="dock-top">
            <Link to="/" className="dock-logo">
              <i className="fas fa-graduation-cap" />
              <span className="stage">Stage</span>
              <span className="up">Up</span>
            </Link>

            <form className="dock-search" role="search" onSubmit={handleQuickSearch}>
              <i className="fas fa-search" aria-hidden="true" />
              <input
                type="search"
                value={quickSearch}
                onChange={(event) => setQuickSearch(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    event.preventDefault();
                    handleQuickSearch(event);
                  }
                }}
                placeholder="Recherche"
                aria-label="Recherche"
              />
            </form>

            <div className="dock-auth">
              <button
                type="button"
                className="dock-icon-btn theme-toggle"
                aria-label={theme === 'dark' ? 'Activer le mode clair' : 'Activer le mode sombre'}
                aria-pressed={theme === 'light'}
                title={theme === 'dark' ? 'Mode clair' : 'Mode sombre'}
                onClick={() => setTheme((current) => (current === 'dark' ? 'light' : 'dark'))}
              >
                <span className="theme-toggle-label">
                  {theme === 'dark' ? 'Mode clair' : 'Mode sombre'}
                </span>
                <i className={theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon'} aria-hidden="true" />
              </button>

              {isAuthenticated ? (
                <>
                  <div className="dock-notifications">
                    <button
                      type="button"
                      className="dock-icon-btn"
                      aria-label="Notifications"
                      aria-expanded={notificationsOpen}
                      onClick={() => setNotificationsOpen((open) => !open)}
                    >
                      <i className="fas fa-bell" aria-hidden="true" />
                      <span className="notification-dot" aria-hidden="true" />
                    </button>
                    {notificationsOpen && (
                      <div className="notifications-panel" role="dialog" aria-label="Notifications">
                        <strong>Notifications</strong>
                        <p>Aucune nouvelle notification.</p>
                      </div>
                    )}
                  </div>

                  <button
                    type="button"
                    className="dock-account"
                    aria-label="Ouvrir mon tableau de bord"
                    aria-expanded={dashboardOpen}
                    onClick={() => setDashboardOpen(true)}
                  >
                    {user?.photo_profil ? (
                      <img className="dock-avatar-img" src={user.photo_profil} alt="" />
                    ) : (
                      <i className="fas fa-user-circle" aria-hidden="true" />
                    )}
                    <span className="dock-user">{displayName}</span>
                  </button>
                </>
              ) : (
                <>
                  <Link
                    to={`/connexion?redirect_url=${encodeURIComponent(location.pathname)}`}
                    className="dock-login"
                  >
                    Connexion
                  </Link>
                  <Link to="/inscription" className="dock-signup">
                    Inscription
                  </Link>
                </>
              )}
            </div>

            <button
              type="button"
              className="mobile-menu-btn"
              aria-label="Ouvrir le menu"
              aria-expanded={mobileOpen}
              onClick={() => setMobileOpen((open) => !open)}
            >
              <span />
              <span />
              <span />
            </button>
          </div>

          <nav className={`dock-menu${mobileOpen ? ' is-open' : ''}`}>
            {NAV_LINKS.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={link.end}
                className={({ isActive }) => `dock-link${isActive ? ' active' : ''}`}
              >
                {link.label}
              </NavLink>
            ))}

            <div className="dock-menu-extras">
              <div className="dock-auth">
                <button
                  type="button"
                  className="dock-icon-btn theme-toggle"
                  aria-label={theme === 'dark' ? 'Activer le mode clair' : 'Activer le mode sombre'}
                  aria-pressed={theme === 'light'}
                  onClick={() => setTheme((current) => (current === 'dark' ? 'light' : 'dark'))}
                >
                  <span className="theme-toggle-label">
                    {theme === 'dark' ? 'Mode clair' : 'Mode sombre'}
                  </span>
                  <i className={theme === 'dark' ? 'fas fa-sun' : 'fas fa-moon'} aria-hidden="true" />
                </button>

                {isAuthenticated ? (
                  <>
                    <button
                      type="button"
                      className="dock-icon-btn"
                      aria-label="Notifications"
                      onClick={() => setNotificationsOpen((open) => !open)}
                    >
                      <i className="fas fa-bell" aria-hidden="true" />
                      <span className="notification-dot" aria-hidden="true" />
                    </button>
                    <button
                      type="button"
                      className="dock-account"
                      aria-label="Ouvrir mon tableau de bord"
                      onClick={() => setDashboardOpen(true)}
                    >
                      <i className="fas fa-user-circle" aria-hidden="true" />
                      <span className="dock-user">{displayName}</span>
                    </button>
                  </>
                ) : (
                  <>
                    <Link
                      to={`/connexion?redirect_url=${encodeURIComponent(location.pathname)}`}
                      className="dock-login"
                    >
                      Connexion
                    </Link>
                    <Link to="/inscription" className="dock-signup">
                      Inscription
                    </Link>
                  </>
                )}
              </div>
            </div>
          </nav>
        </div>
      </header>

      <main className="main-content">
        <div key={location.pathname} ref={pageRef} className="page-transition">
          <Outlet />
        </div>
      </main>

      <footer className="footer" ref={footerRef}>
        <div className="footer-container">
          <div className="footer-section reveal">
            <div className="footer-logo">
              <i className="fas fa-graduation-cap" />
              <span>
                <span className="stage">Stage</span>
                <span className="up">Up</span>
              </span>
            </div>
            <p className="footer-tagline">Connecter les talents aux opportunités</p>
          </div>

          <div className="footer-section reveal">
            <h4>Ressources</h4>
            <ul>
              <li><Link to="/">Accueil</Link></li>
              <li><Link to="/offres">Offres de stage</Link></li>
              <li><Link to="/entreprises">Entreprises</Link></li>
              <li><Link to="/communaute">Communauté</Link></li>
              <li><Link to="/coach">Solliciter un coach</Link></li>
            </ul>
          </div>

          <div className="footer-section reveal">
            <h4>Légal</h4>
            <ul>
              <li><Link to="/a-propos">À propos</Link></li>
              <li><Link to="/conditions">Conditions d'utilisation</Link></li>
              <li><Link to="/confidentialite">Politique de confidentialité</Link></li>
            </ul>
          </div>

          <div className="footer-section reveal">
            <h4>Suivez-nous</h4>
            <div className="social-links">
              <a href="#" className="social-link" aria-label="Facebook"><i className="fab fa-facebook-f" /></a>
              <a href="#" className="social-link" aria-label="LinkedIn"><i className="fab fa-linkedin-in" /></a>
              <a href="#" className="social-link" aria-label="Twitter"><i className="fab fa-twitter" /></a>
              <a href="#" className="social-link" aria-label="Instagram"><i className="fab fa-instagram" /></a>
            </div>
          </div>
        </div>
        <div className="footer-bottom">
          <p>&copy; 2026 Stage Up. Tous les droits réservés.</p>
        </div>
      </footer>

      <AccountModal
        open={dashboardOpen}
        onClose={() => setDashboardOpen(false)}
        onLogout={() => {
          setDashboardOpen(false);
          logout();
        }}
        onProfileUpdated={updateUser}
        userType={userType}
        displayName={displayName}
      />

      <button
        type="button"
        className={`back-to-top${showBackToTop ? ' is-visible' : ''}`}
        onClick={() => window.scrollTo({ top: 0, behavior: 'smooth' })}
        aria-label="Revenir en haut"
        tabIndex={showBackToTop ? 0 : -1}
      >
        <i className="fas fa-arrow-up" aria-hidden="true" />
      </button>
    </>
  );
}
