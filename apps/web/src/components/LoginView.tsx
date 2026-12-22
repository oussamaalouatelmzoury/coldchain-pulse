import { useEffect, useState, type FormEvent } from "react";
import { login } from "../lib/api";
import { API_URL } from "../lib/config";
import { useSession } from "../lib/session";

// Public demo accounts, created by the API on startup
const DEMO = {
  operator: ["operator@coldchain.demo", "operator-demo"],
  viewer: ["viewer@coldchain.demo", "viewer-demo"],
} as const;

export default function LoginView() {
  const { signIn } = useSession();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [busy, setBusy] = useState(false);
  const [slow, setSlow] = useState(false);
  const [error, setError] = useState("");

  // The free API host sleeps when idle: start waking it as soon as the page opens
  useEffect(() => {
    fetch(`${API_URL}/health`).catch(() => {});
  }, []);

  async function attempt(address: string, secret: string) {
    setError("");
    setBusy(true);
    const timer = setTimeout(() => setSlow(true), 3000);
    try {
      signIn(await login(address, secret));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not sign in");
    } finally {
      clearTimeout(timer);
      setSlow(false);
      setBusy(false);
    }
  }

  function onSubmit(e: FormEvent) {
    e.preventDefault();
    void attempt(email, password);
  }

  return (
    <main className="login">
      <div className="login-card">
        <h1>ColdChain Pulse</h1>
        <p className="muted">Real-time monitoring of refrigerated pharmaceutical shipments.</p>

        <form onSubmit={onSubmit}>
          <label>
            Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} autoComplete="username" required />
          </label>
          <label>
            Password
            <input type="password" value={password} onChange={(e) => setPassword(e.target.value)} autoComplete="current-password" required />
          </label>
          {error && <p className="error" role="alert">{error}</p>}
          <button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>

        <div className="demo">
          <p className="muted">Or try a demo account:</p>
          <button disabled={busy} onClick={() => void attempt(...DEMO.operator)}>
            Operator <span className="muted">· acknowledge alerts, AI assistant</span>
          </button>
          <button disabled={busy} onClick={() => void attempt(...DEMO.viewer)}>
            Viewer <span className="muted">· read only</span>
          </button>
        </div>

        {slow && (
          <p className="muted" role="status">
            Waking up the free server — this can take up to a minute…
          </p>
        )}
      </div>
    </main>
  );
}
