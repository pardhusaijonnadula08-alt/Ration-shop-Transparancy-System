import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";

import { TOKEN_STORAGE_KEY } from "../services/apiClient";
import {
  fetchCurrentUser,
  loginAdmin,
  loginMerchant,
  loginUser,
  logoutUser,
} from "../services/authService";

const AuthContext = createContext(null);

export function getDashboardPathForRole(role) {
  if (role === "ADMIN") return "/admin/dashboard";
  if (role === "MERCHANT") return "/merchant/dashboard";
  return "/user/dashboard";
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [initializing, setInitializing] = useState(true);

  const loadSession = useCallback(async () => {
    const token = localStorage.getItem(TOKEN_STORAGE_KEY);
    if (!token) {
      setUser(null);
      setInitializing(false);
      return;
    }

    try {
      const profile = await fetchCurrentUser();
      setUser(profile);
    } catch {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setUser(null);
    } finally {
      setInitializing(false);
    }
  }, []);

  useEffect(() => {
    loadSession();
  }, [loadSession]);

  useEffect(() => {
    const handleUnauthorized = () => {
      localStorage.removeItem(TOKEN_STORAGE_KEY);
      setUser(null);
    };
    window.addEventListener("ration:unauthorized", handleUnauthorized);
    return () => {
      window.removeEventListener("ration:unauthorized", handleUnauthorized);
    };
  }, []);

  const signIn = useCallback(async (role, credentials) => {
    let tokenData;
    if (role === "ADMIN") {
      tokenData = await loginAdmin(credentials);
    } else if (role === "MERCHANT") {
      tokenData = await loginMerchant(credentials);
    } else {
      tokenData = await loginUser(credentials);
    }

    localStorage.setItem(TOKEN_STORAGE_KEY, tokenData.access_token);
    const profile = await fetchCurrentUser();
    setUser(profile);
    return profile;
  }, []);

  const signOut = useCallback(async () => {
    if (user?.role === "USER" && localStorage.getItem(TOKEN_STORAGE_KEY)) {
      try {
        await logoutUser();
      } catch {
        // Proceed with local token cleanup even if backend is unreachable or token expired
      }
    }
    localStorage.removeItem(TOKEN_STORAGE_KEY);
    setUser(null);
  }, [user?.role]);

  const value = useMemo(
    () => ({
      user,
      initializing,
      isAuthenticated: Boolean(user),
      signIn,
      signOut,
      refreshUser: loadSession,
    }),
    [user, initializing, signIn, signOut, loadSession]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth() {
  const context = useContext(AuthContext);
  if (!context) {
    throw new Error("useAuth must be used inside AuthProvider");
  }
  return context;
}
