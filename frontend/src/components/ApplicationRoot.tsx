import {
  useCallback,
  useEffect,
  useState,
} from "react";
import { useQueryClient } from "@tanstack/react-query";

import App from "../App";
import {
  AUTH_EXPIRED_EVENT,
  clearAccessToken,
  getAccessToken,
  getCurrentUser,
  setAccessToken,
  type CurrentUser,
} from "../api/client";
import { AuthScreen } from "./AuthScreen";


export function ApplicationRoot() {
  const activeQueryClient = useQueryClient();
  const [currentUser, setCurrentUser] =
    useState<CurrentUser | null>(null);
  const [isLoading, setIsLoading] =
    useState(Boolean(getAccessToken()));

  const logout = useCallback(() => {
    clearAccessToken();
    setCurrentUser(null);
    setIsLoading(false);
    activeQueryClient.clear();
  }, [activeQueryClient]);

  const loadCurrentUser = useCallback(async () => {
    setIsLoading(true);
    try {
      setCurrentUser(await getCurrentUser());
    } catch {
      logout();
    } finally {
      setIsLoading(false);
    }
  }, [logout]);

  useEffect(() => {
    const bootstrapTimer = window.setTimeout(() => {
      if (getAccessToken()) {
        void loadCurrentUser();
      }
    }, 0);

    window.addEventListener(
      AUTH_EXPIRED_EVENT,
      logout,
    );
    return () => {
      window.clearTimeout(bootstrapTimer);
      window.removeEventListener(
        AUTH_EXPIRED_EVENT,
        logout,
      );
    };
  }, [loadCurrentUser, logout]);

  async function handleAuthenticated(token: string) {
    setAccessToken(token);
    await loadCurrentUser();
  }

  if (isLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center px-4">
        <div className="rounded-3xl border border-white/10 bg-slate-950/70 px-8 py-6 text-center text-slate-300 shadow-2xl">
          Cargando tu entrenador…
        </div>
      </main>
    );
  }

  if (!currentUser) {
    return (
      <AuthScreen
        onAuthenticated={handleAuthenticated}
      />
    );
  }

  return (
    <App
      currentUser={currentUser}
      onLogout={logout}
    />
  );
}
