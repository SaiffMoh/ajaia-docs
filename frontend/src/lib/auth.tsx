import { createContext, useCallback, useContext, useMemo, useState, type ReactNode } from "react";
import { api, session } from "./api";
import type { User } from "./types";

interface AuthCtx {
  user: User | null;
  login: (email: string, password: string) => Promise<void>;
  register: (body: { name: string; email: string; password: string; invite_code: string }) => Promise<void>;
  logout: () => void;
}
const Ctx = createContext<AuthCtx | null>(null);

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<User | null>(() => (session.token ? session.user : null));
  const login = useCallback(async (email: string, password: string) => {
    const r = await api.login(email.trim(), password);
    session.set(r.access_token, r.user);
    setUser(r.user);
  }, []);
  const register = useCallback(async (body: { name: string; email: string; password: string; invite_code: string }) => {
    const r = await api.register({ ...body, name: body.name.trim(), email: body.email.trim() });
    session.set(r.access_token, r.user);
    setUser(r.user);
  }, []);
  const logout = useCallback(() => { session.clear(); setUser(null); }, []);
  const value = useMemo(() => ({ user, login, register, logout }), [user, login, register, logout]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useAuth() {
  const c = useContext(Ctx);
  if (!c) throw new Error("useAuth outside AuthProvider");
  return c;
}
