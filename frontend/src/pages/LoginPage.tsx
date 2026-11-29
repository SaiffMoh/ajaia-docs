import ThemeToggle from "../components/ThemeToggle";
import { useEffect, useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { api, friendlyError } from "../lib/api";
import { useAuth } from "../lib/auth";

const DEMO = [
  { email: "alice@ajaia.test", name: "Alice", hint: "Owns the documents; shares with Bob (editor) and Carol (viewer)" },
  { email: "bob@ajaia.test", name: "Bob", hint: "Editor on Alice's Welcome doc" },
  { email: "carol@ajaia.test", name: "Carol", hint: "Read-only viewer on Alice's Q3 notes" },
];

export default function LoginPage() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [signupEnabled, setSignupEnabled] = useState(false);

  useEffect(() => {
    let alive = true;
    api.authConfig().then((c) => { if (alive) setSignupEnabled(c.signup_enabled); }).catch(() => {});
    return () => { alive = false; };
  }, []);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await login(email, password);
      nav("/", { replace: true });
    } catch (err) {
      setError(friendlyError(err));
    } finally {
      setBusy(false);
    }
  }

  const input = "w-full rounded-md border border-line bg-paper px-3 py-2.5 text-base";
  return (
    <main className="grid min-h-screen place-items-center px-4 py-10">
      <div className="fixed right-3 top-3"><ThemeToggle /></div>
      <div className="w-full max-w-sm">
        <div className="mb-6 flex items-center gap-2 text-xl font-semibold tracking-tight">
          <span className="grid h-8 w-8 place-items-center rounded-md bg-accent text-accent-ink" aria-hidden="true">A</span>
          Ajaia Docs
        </div>
        <form onSubmit={submit} className="rounded-xl border border-line bg-paper p-6 shadow-sm">
          <h1 className="mb-1 font-serif text-2xl font-semibold">Sign in</h1>
          <p className="mb-5 text-sm text-muted">Write, share and keep your documents in one calm place.</p>
          <label htmlFor="email" className="mb-1 block text-sm font-medium">Email</label>
          <input id="email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} className={`${input} mb-3`} />
          <label htmlFor="password" className="mb-1 block text-sm font-medium">Password</label>
          <input id="password" type="password" autoComplete="current-password" required value={password} onChange={(e) => setPassword(e.target.value)} className={`${input} mb-4`} />
          {error && <p role="alert" className="mb-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}
          <button disabled={busy} className="w-full rounded-md bg-accent py-2.5 font-medium text-accent-ink hover:opacity-90 disabled:opacity-60">
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
        {signupEnabled && (
          <p className="mt-4 text-center text-sm text-muted">
            Have an invite code? <Link to="/signup" className="text-accent underline">Create an account</Link>
          </p>
        )}

        <section className="mt-6" aria-labelledby="demo-h">
          <h2 id="demo-h" className="mb-2 text-sm font-medium text-muted">Demo accounts (password: Password123!)</h2>
          <div className="flex flex-col gap-2">
            {DEMO.map((d) => (
              <button
                key={d.email}
                type="button"
                onClick={() => { setEmail(d.email); setPassword("Password123!"); setError(null); }}
                className="rounded-lg border border-line bg-paper px-3 py-2 text-left hover:border-accent"
              >
                <div className="text-sm font-medium">{d.name} <span className="font-normal text-muted">· {d.email}</span></div>
                <div className="text-xs text-muted">{d.hint}</div>
              </button>
            ))}
          </div>
        </section>
      </div>
    </main>
  );
}
