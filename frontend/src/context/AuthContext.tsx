import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { authService } from '../services/authService';
import { getDevAccessToken, onColdStartChange } from '../services/apiClient';
import { isDevAuthEnabled, supabase } from '../services/supabaseClient';
import type { AuthMeResponse } from '../types/api';

interface AuthContextValue {
  me: AuthMeResponse | null;
  loading: boolean;
  wakingServer: boolean;
  refreshMe: () => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [me, setMe] = useState<AuthMeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [wakingServer, setWakingServer] = useState(false);

  const refreshMe = useCallback(async () => {
    try {
      const hasToken = isDevAuthEnabled
        ? Boolean(getDevAccessToken())
        : Boolean((await supabase.auth.getSession()).data.session?.access_token);
      if (!hasToken) {
        setMe(null);
        return;
      }
      const data = await authService.me();
      setMe(data);
      if (data.active_company_id && !localStorage.getItem('active_company_id')) {
        localStorage.setItem('active_company_id', data.active_company_id);
      }
    } catch {
      setMe(null);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    onColdStartChange(setWakingServer);
    refreshMe();
    if (!isDevAuthEnabled) {
      const { data: sub } = supabase.auth.onAuthStateChange(() => {
        refreshMe();
      });
      return () => {
        sub.subscription.unsubscribe();
        onColdStartChange(null);
      };
    }
    return () => onColdStartChange(null);
  }, [refreshMe]);

  const signOut = useCallback(async () => {
    await authService.signOut();
    setMe(null);
  }, []);

  return (
    <AuthContext.Provider value={{ me, loading, wakingServer, refreshMe, signOut }}>
      {wakingServer && (
        <div className="fixed bottom-4 left-4 z-50 glass-strong px-4 py-2 text-xs font-medium text-strong shadow-lg">
          Waking up the server… please wait a moment.
        </div>
      )}
      {children}
    </AuthContext.Provider>
  );
};

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider');
  return ctx;
}
