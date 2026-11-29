import { useCallback, useEffect, useRef, useState } from "react";
import { api, friendlyError } from "../lib/api";
import type { ProjectMember, ShareRole, User } from "../lib/types";
import Avatar from "./Avatar";

const FOCUSABLE = 'button:not(:disabled), select:not(:disabled), input:not(:disabled), [href]';

export default function ProjectMembersDialog({
  projectId, owner, members, canManage, onChanged, onClose,
}: {
  projectId: number; owner: User; members: ProjectMember[]; canManage: boolean; onChanged: () => void; onClose: () => void;
}) {
  const [users, setUsers] = useState<User[]>([]);
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<ShareRole>("viewer");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  const loadUsers = useCallback(() => {
    if (canManage) api.users().then(setUsers).catch(() => {});
  }, [canManage]);
  useEffect(() => { loadUsers(); }, [loadUsers]);

  useEffect(() => {
    box.current?.querySelector<HTMLElement>("select, input, button")?.focus();
    const key = (e: KeyboardEvent) => {
      if (e.key === "Escape") { onClose(); return; }
      if (e.key !== "Tab" || !box.current) return;
      const els = Array.from(box.current.querySelectorAll<HTMLElement>(FOCUSABLE));
      if (!els.length) return;
      const first = els[0], last = els[els.length - 1];
      if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
      else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
      else if (!box.current.contains(document.activeElement)) { e.preventDefault(); first.focus(); }
    };
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [onClose]);

  async function upsert(targetEmail: string, r: ShareRole) {
    setBusy(true);
    setError(null);
    try {
      await api.addProjectMember(projectId, targetEmail.trim(), r);
      setEmail("");
      onChanged();
    } catch (e) { setError(friendlyError(e)); } finally { setBusy(false); }
  }
  async function remove(userId: number) {
    setError(null);
    try { await api.removeProjectMember(projectId, userId); onChanged(); } catch (e) { setError(friendlyError(e)); }
  }

  const memberIds = new Set(members.map((m) => m.user.id));
  const candidates = users.filter((u) => !memberIds.has(u.id));
  const sel = "rounded-md border border-line bg-paper px-2 py-2 text-sm";

  return (
    <div className="fade-in fixed inset-0 z-30 grid place-items-center bg-black/30 p-4" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby="members-title" className="dialog-in w-full max-w-md rounded-xl bg-paper p-5 shadow-2xl">
        <div className="mb-4 flex items-center justify-between">
          <h2 id="members-title" className="text-lg font-semibold">Project members</h2>
          <button onClick={onClose} aria-label="Close" className="rounded-md px-2 py-1 text-muted hover:bg-hover">✕</button>
        </div>

        {canManage && (
          <form className="mb-4 flex flex-col gap-2" onSubmit={(e) => { e.preventDefault(); if (email) void upsert(email, role); }}>
            <label className="text-sm font-medium" htmlFor="member-email">Add person</label>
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
              <input id="member-email" type="email" placeholder="or type an email" value={email} onChange={(e) => setEmail(e.target.value)} className={`${sel} min-w-0 flex-1`} />
              <button disabled={!email || busy} className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-ink hover:opacity-90 disabled:opacity-50">Add</button>
            </div>
          </form>
        )}

        {error && <p role="alert" className="mb-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}

        <h3 className="mb-2 text-sm font-medium">People in this project</h3>
        <ul className="divide-y divide-line">
          <li className="flex items-center gap-3 py-2">
            <Avatar name={owner.name} />
            <div className="min-w-0 flex-1">
              <div className="truncate text-sm font-medium">{owner.name}</div>
              <div className="truncate text-xs text-muted">{owner.email}</div>
            </div>
            <span className="text-xs text-muted">Owner</span>
          </li>
          {members.map((m) => (
            <li key={m.user.id} className="flex items-center gap-3 py-2">
              <Avatar name={m.user.name} />
              <div className="min-w-0 flex-1">
                <div className="truncate text-sm font-medium">{m.user.name}</div>
                <div className="truncate text-xs text-muted">{m.user.email}</div>
              </div>
              {canManage ? (
                <div className="flex items-center gap-2">
                  <select aria-label={`Role for ${m.user.name}`} className={sel} value={m.role} onChange={(e) => void upsert(m.user.email, e.target.value as ShareRole)}>
                    <option value="viewer">Viewer</option>
                    <option value="editor">Editor</option>
                  </select>
                  <button onClick={() => void remove(m.user.id)} aria-label={`Remove ${m.user.name}`} className="rounded-md px-2 py-1 text-sm text-danger-text hover:bg-danger-soft">Remove</button>
                </div>
              ) : (
                <span className="text-xs text-muted">{m.role === "editor" ? "Editor" : "Viewer"}</span>
              )}
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
