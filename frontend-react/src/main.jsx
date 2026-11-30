import React from 'react';
import ReactDOM from 'react-dom/client';
import { BrowserRouter } from 'react-router-dom';
import App from './App.jsx';
import { AuthProvider } from './lib/auth.jsx';
import './styles/style.css';
import './styles/app.css';
import './styles/auth-ui.css';
import './styles/auth-pages.css';
import './styles/community.css';
import './styles/entreprises.css';
import './styles/offres.css';
import './styles/remerciement.css';
import './styles/animations.css';
import './styles/filter-select.css';
import './styles/home.css';
import './styles/cv-conforme.css';
import './styles/coach.css';
import './styles/account.css';
import './styles/access.css';
import './styles/editorial.css';
import './styles/theme.css';

ReactDOM.createRoot(document.getElementById('root')).render(
  <React.StrictMode>
    <BrowserRouter>
      <AuthProvider>
        <App />
      </AuthProvider>
    </BrowserRouter>
  </React.StrictMode>,
);
