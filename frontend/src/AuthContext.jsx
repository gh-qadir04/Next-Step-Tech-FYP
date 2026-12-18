// Auth state: user + JWT tokens persisted in localStorage.
import { createContext, useContext, useEffect, useState } from "react";
import api from "./api";

const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(() => {
    try { return JSON.parse(localStorage.getItem("user")); } catch { return null; }
  });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    // Validate the stored token on load.
    const token = localStorage.getItem("access");
    if (!token) { setLoading(false); return; }
    api.get("/auth/me").then((res) => setUser(res.data))
      .catch(() => { setUser(null); localStorage.clear(); })
      .finally(() => setLoading(false));
  }, []);

  const saveAuth = (data) => {
    localStorage.setItem("access", data.tokens.access);
    localStorage.setItem("refresh", data.tokens.refresh);
    localStorage.setItem("user", JSON.stringify(data.user));
    setUser(data.user);
  };

  const login = async (email, password) => {
    const res = await api.post("/auth/login", { email, password });
    saveAuth(res.data);
    return res.data.user;
  };

  const loginWithData = (data) => { saveAuth(data); return data.user; };
  const googleLogin = async (credential) => {
    const res = await api.post("/auth/google", { credential });
    return loginWithData(res.data);
  };
  const requestEmailCode = async (email) => {
    const res = await api.post("/auth/email-code/request", { email });
    return res.data;
  };
  const verifyEmailCode = async (email, code) => {
    const res = await api.post("/auth/email-code/verify", { email, code });
    return loginWithData(res.data);
  };

  const register = async (name, username, email, password) => {
    const res = await api.post("/auth/register", { name, username, email, password });
    saveAuth(res.data);
    return res.data.user;
  };

  const logout = () => {
    localStorage.clear();
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, register, logout, setUser, googleLogin, requestEmailCode, verifyEmailCode }}>
      {children}
    </AuthContext.Provider>
  );
}

export const useAuth = () => useContext(AuthContext);
