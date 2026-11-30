import { createContext, useCallback, useContext, useMemo, useState } from 'react';

// L'ancien frontend écrivait deux séries de clés (une "moderne" et une
// "legacy"). On les lit toutes pour rester compatible avec une session déjà
// ouverte, mais on n'écrit que ces clés lors d'une nouvelle connexion.
function readStoredAuth() {
  const token = localStorage.getItem('token') || localStorage.getItem('authToken');
  const userType = localStorage.getItem('user_type') || localStorage.getItem('userType');
  const companyName = localStorage.getItem('company_name');

  let user = null;
  try {
    const raw = localStorage.getItem('user');
    if (raw) user = JSON.parse(raw);
  } catch {
    user = null;
  }

  if (!user && (userType || companyName)) {
    user = {
      user_type: userType,
      company: companyName || undefined,
    };
  }

  return { token, userType, user };
}

const AuthContext = createContext(null);

export function getAuthToken() {
  return localStorage.getItem('token') || localStorage.getItem('authToken');
}

export function AuthProvider({ children }) {
  const [{ token, userType, user }, setAuth] = useState(readStoredAuth);

  const login = useCallback((data) => {
    const newToken = data?.token || null;
    const newUserType = data?.user_type || null;
    const nextUser = {
      ...(data || {}),
      user_type: newUserType,
    };

    if (newToken) {
      localStorage.setItem('token', newToken);
      localStorage.setItem('authToken', newToken);
    }
    if (newUserType) {
      localStorage.setItem('user_type', newUserType);
      localStorage.setItem('userType', newUserType);
    }
    if (newUserType === 'entreprise' && data?.company) {
      localStorage.setItem('company_name', data.company);
    }
    localStorage.setItem('user', JSON.stringify(nextUser));

    setAuth({ token: newToken, userType: newUserType, user: nextUser });
  }, []);

  const updateUser = useCallback((data) => {
    setAuth((current) => {
      const nextUser = { ...(current.user || {}), ...data };
      localStorage.setItem('user', JSON.stringify(nextUser));
      if (data.company) localStorage.setItem('company_name', data.company);
      return { ...current, user: nextUser };
    });
  }, []);

  const logout = useCallback(() => {
    ['token', 'authToken', 'user_type', 'userType', 'company_name', 'user'].forEach((key) =>
      localStorage.removeItem(key),
    );
    setAuth({ token: null, userType: null, user: null });
  }, []);

  const value = useMemo(
    () => ({
      token,
      user,
      userType,
      isAuthenticated: Boolean(token),
      login,
      logout,
      updateUser,
    }),
    [token, user, userType, login, logout, updateUser],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) throw new Error('useAuth doit être utilisé dans un AuthProvider');
  return context;
}
