import { createContext, useCallback, useContext, useEffect, useState } from 'react';
import {
  apiRequest,
  setSlowStateHandler,
  setUnauthorizedHandler,
} from '../api/client';

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [checkingSession, setCheckingSession] = useState(true);
  const [slowLoading, setSlowLoading] = useState(false);
  const [sessionMessage, setSessionMessage] = useState('');

  useEffect(() => {
    setSlowStateHandler(setSlowLoading);
    setUnauthorizedHandler((msg) => {
      setUser(null);
      setSessionMessage(msg || 'Your session has expired. Please log in again.');
    });

    return () => {
      setSlowStateHandler(null);
      setUnauthorizedHandler(null);
    };
  }, []);

  useEffect(() => {
    let cancelled = false;
    async function checkSession() {
      try {
        const data = await apiRequest('/auth/me', {
          skipUnauthorizedHandler: true,
        });
        if (!cancelled) {
          setUser({ username: data.username });
          setSessionMessage('');
        }
      } catch {
        if (!cancelled) {
          setUser(null);
        }
      } finally {
        if (!cancelled) {
          setCheckingSession(false);
        }
      }
    }
    checkSession();
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (username, password) => {
    const data = await apiRequest('/auth/login', {
      method: 'POST',
      body: { username, password },
      skipUnauthorizedHandler: true,
    });
    setUser({ username: data.username });
    setSessionMessage('');
    return data;
  }, []);

  const logout = useCallback(async () => {
    try {
      await apiRequest('/auth/logout', {
        method: 'POST',
        body: {},
        skipUnauthorizedHandler: true,
      });
    } catch {
      // Clear local auth state even if the session already expired on the server
    } finally {
      setUser(null);
      setSessionMessage('');
    }
  }, []);

  const clearSessionMessage = useCallback(() => {
    setSessionMessage('');
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        checkingSession,
        slowLoading,
        sessionMessage,
        login,
        logout,
        clearSessionMessage,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider');
  }
  return ctx;
}
