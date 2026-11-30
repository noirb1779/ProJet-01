import { Navigate, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout.jsx';
import Accueil from './pages/Accueil.jsx';
import Entreprises from './pages/Entreprises.jsx';
import Offres from './pages/Offres.jsx';
import Communaute from './pages/Communaute.jsx';
import Connexion from './pages/Connexion.jsx';
import Inscription from './pages/Inscription.jsx';
import Merci from './pages/Merci.jsx';
import Info from './pages/Info.jsx';
import CvConforme from './pages/CvConforme.jsx';
import Coach from './pages/Coach.jsx';
import { useAuth } from './lib/auth.jsx';

function GuestRoute({ children }) {
  const { isAuthenticated } = useAuth();
  return isAuthenticated ? <Navigate to="/" replace /> : children;
}

export default function App() {
  return (
    <Routes>
      {/* Les parcours d'authentification n'ont pas de dock, comme dans l'original. */}
      <Route
        path="/connexion"
        element={
          <GuestRoute>
            <Connexion />
          </GuestRoute>
        }
      />
      <Route
        path="/inscription"
        element={
          <GuestRoute>
            <Inscription />
          </GuestRoute>
        }
      />

      <Route element={<Layout />}>
        <Route path="/" element={<Accueil />} />
        <Route path="/entreprises" element={<Entreprises />} />
        <Route path="/offres" element={<Offres />} />
        <Route path="/communaute" element={<Communaute />} />
        <Route path="/merci" element={<Merci />} />
        <Route path="/mot-de-passe-oublie" element={<Info topic="mot-de-passe-oublie" />} />
        <Route path="/a-propos" element={<Info topic="a-propos" />} />
        <Route path="/cv-conforme" element={<CvConforme />} />
        <Route path="/coach" element={<Coach />} />
        <Route path="/conditions" element={<Info topic="conditions" />} />
        <Route path="/confidentialite" element={<Info topic="confidentialite" />} />
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
