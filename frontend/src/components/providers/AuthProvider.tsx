"use client";

import React, {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useState,
} from "react";
import {
  getMe,
  login as apiLogin,
  logout as apiLogout,
  verifyLoginOtp as apiVerifyLoginOtp,
  verifyRegisterOtp as apiVerifyRegisterOtp,
} from "@/lib/api";
import type { AuthUser, LoginPayload, OtpVerifyPayload } from "@/types/library";

interface AuthContextValue {
  user: AuthUser | null;
  loading: boolean;
  refreshUser: () => Promise<AuthUser | null>;
  login: (payload: LoginPayload) => Promise<AuthUser>;
  verifyLoginOtp: (payload: OtpVerifyPayload) => Promise<AuthUser>;
  verifyRegisterOtp: (payload: OtpVerifyPayload) => Promise<AuthUser>;
  logout: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [loading, setLoading] = useState<boolean>(true);

  const refreshUser = useCallback(async (): Promise<AuthUser | null> => {
    try {
      const current = await getMe();
      setUser(current);
      return current;
    } catch {
      setUser(null);
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshUser();
  }, [refreshUser]);

  const login = useCallback(async (payload: LoginPayload): Promise<AuthUser> => {
    const loggedIn = await apiLogin(payload);
    setUser(loggedIn);
    return loggedIn;
  }, []);

  const verifyLoginOtp = useCallback(
    async (payload: OtpVerifyPayload): Promise<AuthUser> => {
      const loggedIn = await apiVerifyLoginOtp(payload);
      setUser(loggedIn);
      return loggedIn;
    },
    []
  );

  const verifyRegisterOtp = useCallback(
    async (payload: OtpVerifyPayload): Promise<AuthUser> => {
      const created = await apiVerifyRegisterOtp(payload);
      setUser(created);
      return created;
    },
    []
  );

  const logout = useCallback(async (): Promise<void> => {
    try {
      await apiLogout();
    } finally {
      setUser(null);
    }
  }, []);

  return (
    <AuthContext.Provider
      value={{
        user,
        loading,
        refreshUser,
        login,
        verifyLoginOtp,
        verifyRegisterOtp,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return ctx;
}
