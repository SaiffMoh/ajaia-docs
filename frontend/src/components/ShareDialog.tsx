import { useCallback, useEffect, useRef, useState } from "react";
import { api, friendlyError } from "../lib/api";
import type { Share, ShareRole, User } from "../lib/types";

export default function ShareDialog({ docId, onClose }: { docId: number; onClose: () => void }) {
  const [shares, setShares] = useState<Share[] | null>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<ShareRole>("viewer");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  const load = useCallback(async () => {
    try {
      const [s, u] = await Promise.all([api.listShares(docId), api.users()]);
      setShares(s);
      setUsers(u);
    } catch (e) { setError(friendlyError(e)); setShares([]); }
  }, [docId]);
  useEffect(() => { void load(); }, [load]);
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const sel = 'button:not(:disabled), select:not(:disabled), input:not(:disabled), [href], [tabindex]:not([tabindex="-1"])';
    box.current?.querySelector<HTMLElement>("select, input")?.focus();
    const trap = (e: KeyboardEvent) => {
      if (e.key !== "Tab" || !box.current) return;
      const els = Array.from(box.current.querySelectorAll<HTMLElement>(sel));
      if (!els.length) return;
      const first = els[0], last = els[els.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      else if (!box.current.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", trap);
    return () => document.removeEventListener("keydown", trap);
  }, []);
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") onClose(); };
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [onClose]);

  async function upsert(targetEmail: string, r: ShareRole) {
    setBusy(true);
    setError(null);
    try {
      await api.addShare(docId, targetEmail.trim(), r);
      setEmail("");
      await load();
    } catch (e) { setError(friendlyError(e)); } finally { setBusy(false); }
  }
  async function remove(userId: number) {
    setError(null);
    try { await api.removeShare(docId, userId); await load(); } catch (e) { setError(friendlyError(e)); }
  }

  const sharedIds = new Set((shares ?? []).map((s) => s.user.id));
  const candidates = users.filter((u) => !sharedIds.has(u.id));
  const sel = "rounded-md border border-line bg-paper px-2 py-2 text-sm";

  return (
    <div className="fade-in fixed inset-0 z-30 grid place-items-center bg-black/30 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby="share-title" className="dialog-in w-full max-w-md rounded-xl bg-paper p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 id="share-title" className="text-lg font-semibold">Share document</h2>
          <button onClick={onClose} aria-label="Close" className="rounded-md px-2 py-1 text-muted hover:bg-hover">✕</button>
        </div>

        <form
          className="mb-4 flex flex-col gap-2"
          onSubmit={(e) => { e.preventDefault(); if (email) void upsert(email, role); }}
        >
          <label className="text-sm font-medium" htmlFor="share-email">Add person</label>
          <div className="flex flex-wrap gap-2">
            <select
              aria-label="Pick a teammate"
              className={`${sel} min-w-0 flex-1`}
              value={candidates.some((u) => u.email === email) ? email : ""}
              onChange={(e) => setEmail(e.target.value)}
            >
              <option value="">Pick a teammate…</option>
              {candidates.map((u) => <option key={u.id} value={u.email}>{u.name} ({u.email})</option>)}
            </select>
            <select aria-label="Role" className={sel} value={role} onChange={(e) => setRole(e.target.value as ShareRole)}>
              <option value="viewer">Viewer</option>
              <option value="editor">Editor</option>
            </select>
          </div>
          <div className="flex gap-2">
            <input
              id="share-email"
              type="email"
              placeholder="or type an email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={`${sel} min-w-0 flex-1`}
            />
            <button disabled={!email || busy} className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-ink hover:opacity-90 disabled:opacity-50">
              Share
            </button>
          </div>
        </form>

        {error && <p role="alert" className="mb-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}

        <h3 className="mb-2 text-sm font-medium">People with access</h3>
        {shares === null ? (
          <p className="text-sm text-muted">Loading…</p>
        ) : shares.length === 0 ? (
          <p className="text-sm text-muted">Not shared with anyone yet.</p>
        ) : (
          <ul className="divide-y divide-line">
            {shares.map((s) => (
              <li key={s.user.id} className="flex items-center justify-between gap-2 py-2">
                <div className="min-w-0">
                  <div className="truncate text-sm font-medium">{s.user.name}</div>
                  <div className="truncate text-xs text-muted">{s.user.email}</div>
                </div>
                <div className="flex items-center gap-2">
                  <select
                    aria-label={`Role for ${s.user.name}`}
                    className={sel}
                    value={s.role}
                    onChange={(e) => void upsert(s.user.email, e.target.value as ShareRole)}
                  >
                    <option value="viewer">Viewer</option>
                    <option value="editor">Editor</option>
                  </select>
                  <button onClick={() => void remove(s.user.id)} className="rounded-md px-2 py-1 text-sm text-danger-text hover:bg-danger-soft" aria-label={`Remove ${s.user.name}`}>
                    Remove
                  </button>
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
