import { createContext, useCallback, useContext, useEffect, useState, type ReactNode } from "react";

export interface Session {
  token: string;
  email: string;
  role: "operator" | "viewer";
  expiresAt: string;
}

const KEY = "coldchain:session";

function load(): Session | null {
  try {
    const raw = sessionStorage.getItem(KEY);
    if (!raw) return null;
    const session = JSON.parse(raw) as Session;
    return Date.parse(session.expiresAt) > Date.now() ? session : null;
  } catch {
    return null;
  }
}

// Module-level copy so plain functions (fetch, WebSocket) can read the token
let current: Session | null = load();
export const getToken = () => current?.token ?? null;

interface SessionContext {
  session: Session | null;
  signIn: (s: Session) => void;
  signOut: () => void;
}

const Ctx = createContext<SessionContext | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const [session, setSession] = useState<Session | null>(current);

  const signIn = useCallback((s: Session) => {
    current = s;
    try {
      sessionStorage.setItem(KEY, JSON.stringify(s));
    } catch {
      // storage unavailable: the session still works until the tab is reloaded
    }
    setSession(s);
  }, []);

  const signOut = useCallback(() => {
    current = null;
    try {
      sessionStorage.removeItem(KEY);
    } catch {
      // ignore
    }
    setSession(null);
  }, []);

  // Any 401 from the API ends the session
  useEffect(() => {
    window.addEventListener("auth:expired", signOut);
    return () => window.removeEventListener("auth:expired", signOut);
  }, [signOut]);

  // End the session exactly when the token expires (the WebSocket can't report a 401)
  useEffect(() => {
    if (!session) return;
    const timer = setTimeout(signOut, Date.parse(session.expiresAt) - Date.now());
    return () => clearTimeout(timer);
  }, [session, signOut]);

  return <Ctx.Provider value={{ session, signIn, signOut }}>{children}</Ctx.Provider>;
}

export function useSession() {
  const ctx = useContext(Ctx);
  if (!ctx) throw new Error("useSession must be used inside SessionProvider");
  return ctx;
}
