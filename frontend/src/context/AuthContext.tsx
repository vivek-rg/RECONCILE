import React, { createContext, useContext, useState, useEffect, ReactNode } from 'react';
import { EnterpriseUser, DemoAccount, OrganizationType } from '../types';
import { api, setAuthToken, getAuthToken } from '../api/client';

interface AuthContextType {
  user: EnterpriseUser | null;
  token: string | null;
  demoAccounts: DemoAccount[];
  loading: boolean;
  error: string | null;
  isBuyer: boolean;
  isSeller: boolean;
  activeOrgType: OrganizationType;
  login: (email: string, password?: string) => Promise<void>;
  logout: () => void;
  switchAccount: (email: string) => Promise<void>;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<EnterpriseUser | null>(null);
  const [token, setToken] = useState<string | null>(getAuthToken());
  const [demoAccounts, setDemoAccounts] = useState<DemoAccount[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  // Initialize demo accounts and verify existing session
  useEffect(() => {
    let mounted = true;

    async function initAuth() {
      try {
        setLoading(true);
        // Fetch demo accounts for switcher
        const demoRes = await api.getDemoAccounts();
        if (mounted && demoRes?.accounts) {
          setDemoAccounts(demoRes.accounts);
        }

        // Check if token exists
        const existingToken = getAuthToken();
        if (existingToken) {
          try {
            const me = await api.getMe();
            if (mounted) {
              setUser(me);
              setToken(existingToken);
            }
          } catch (e) {
            // Token expired or invalid, default to buyer demo account
            if (mounted) {
              await loginWithEmail('buyer@gmail.com');
            }
          }
        } else {
          // Auto-login as default buyer for seamless demo
          if (mounted) {
            await loginWithEmail('buyer@gmail.com');
          }
        }
      } catch (err: any) {
        console.error('Failed to initialize auth:', err);
        if (mounted) setError(err.message || 'Auth initialization failed');
      } finally {
        if (mounted) setLoading(false);
      }
    }

    initAuth();
    return () => {
      mounted = false;
    };
  }, []);

  const loginWithEmail = async (email: string, password = '123') => {
    try {
      setError(null);
      const res = await api.login(email, password);
      setUser(res.user);
      setToken(res.access_token);
      setAuthToken(res.access_token);
    } catch (err: any) {
      setError(err.message || 'Login failed');
      throw err;
    }
  };

  const login = async (email: string, password = '123') => {
    setLoading(true);
    try {
      await loginWithEmail(email, password);
    } finally {
      setLoading(false);
    }
  };

  const switchAccount = async (email: string) => {
    setLoading(true);
    try {
      await loginWithEmail(email, '123');
    } finally {
      setLoading(false);
    }
  };

  const logout = () => {
    setUser(null);
    setToken(null);
    setAuthToken(null);
  };

  const isBuyer = user?.organization_type === 'buyer';
  const isSeller = user?.organization_type === 'seller';
  const activeOrgType: OrganizationType = user?.organization_type || 'buyer';

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        demoAccounts,
        loading,
        error,
        isBuyer,
        isSeller,
        activeOrgType,
        login,
        logout,
        switchAccount,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
