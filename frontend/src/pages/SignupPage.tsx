import { useState, type FormEvent } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Eye, EyeOff } from "lucide-react";
import ThemeToggle from "../components/ThemeToggle";
import { friendlyError } from "../lib/api";
import { useAuth } from "../lib/auth";

export default function SignupPage() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [show, setShow] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await register({ name, email, password, invite_code: code.trim() });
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
          <h1 className="mb-1 font-serif text-2xl font-semibold">Create your account</h1>
          <p className="mb-5 text-sm text-muted">You'll need an invite code to join.</p>
          <label htmlFor="name" className="mb-1 block text-sm font-medium">Name</label>
          <input id="name" autoComplete="name" required maxLength={80} value={name} onChange={(e) => setName(e.target.value)} className={`${input} mb-3`} />
          <label htmlFor="email" className="mb-1 block text-sm font-medium">Email</label>
          <input id="email" type="email" autoComplete="username" required value={email} onChange={(e) => setEmail(e.target.value)} className={`${input} mb-3`} />
          <label htmlFor="password" className="mb-1 block text-sm font-medium">Password</label>
          <div className="relative">
            <input
              id="password" type={show ? "text" : "password"} autoComplete="new-password" required minLength={10}
              aria-describedby="pw-hint" value={password} onChange={(e) => setPassword(e.target.value)} className={`${input} pr-11`}
            />
            <button
              type="button" onClick={() => setShow((s) => !s)} aria-pressed={show}
              aria-label={show ? "Hide password" : "Show password"} title={show ? "Hide password" : "Show password"}
              className="absolute right-1 top-1/2 grid h-9 w-9 -translate-y-1/2 place-items-center rounded-md text-muted hover:bg-hover"
            >
              {show ? <EyeOff size={17} aria-hidden="true" /> : <Eye size={17} aria-hidden="true" />}
            </button>
          </div>
          <p id="pw-hint" className="mb-3 mt-1 text-xs text-muted">At least 10 characters, with a letter and a number</p>
          <label htmlFor="invite" className="mb-1 block text-sm font-medium">Invite code</label>
          <input id="invite" autoComplete="off" required value={code} onChange={(e) => setCode(e.target.value)} className={`${input} mb-4`} />
          {error && <p role="alert" className="mb-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}
          <button disabled={busy} className="w-full rounded-md bg-accent py-2.5 font-medium text-accent-ink hover:opacity-90 disabled:opacity-60">
            {busy ? "Creating account…" : "Create account"}
          </button>
        </form>
        <p className="mt-4 text-center text-sm text-muted">
          Already have an account? <Link to="/login" className="text-accent underline">Sign in</Link>
        </p>
      </div>
    </main>
  );
}
