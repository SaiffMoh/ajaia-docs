import { useEffect, useRef, useState, type FormEvent } from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { FileStack, Plus } from "lucide-react";
import { api, friendlyError } from "../lib/api";
import type { ProjectSummary, Role } from "../lib/types";

const dot: Record<Role, string> = { owner: "bg-accent", editor: "bg-accent/60", viewer: "bg-warning" };
const roleLabel: Record<Role, string> = { owner: "Owner", editor: "Editor", viewer: "Viewer" };

export default function Sidebar({ activeProjectId }: { activeProjectId?: number }) {
  const nav = useNavigate();
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [adding, setAdding] = useState(false);
  const [name, setName] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const input = useRef<HTMLInputElement>(null);

  useEffect(() => {
    let alive = true;
    api.listProjects().then((p) => { if (alive) setProjects(p); }).catch(() => { if (alive) setProjects([]); });
    return () => { alive = false; };
  }, [activeProjectId]);
  useEffect(() => { if (adding) input.current?.focus(); }, [adding]);

  async function create(e: FormEvent) {
    e.preventDefault();
    if (!name.trim()) return;
    setBusy(true);
    setError(null);
    try {
      const p = await api.createProject(name.trim());
      setName("");
      setAdding(false);
      nav(`/projects/${p.id}`);
    } catch (err) { setError(friendlyError(err)); } finally { setBusy(false); }
  }

  const link = ({ isActive }: { isActive: boolean }) =>
    `flex items-center gap-2 rounded-md px-2.5 py-1.5 text-sm ${isActive ? "bg-accent-soft font-medium text-accent-text" : "text-ink hover:bg-hover"}`;

  const addUi = (
    <div className="mt-2 md:w-56">
        {adding ? (
          <form onSubmit={create} className="px-1">
            <input
              ref={input}
              aria-label="Project name"
              value={name}
              maxLength={120}
              placeholder="Project name"
              onChange={(e) => setName(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Escape") { setAdding(false); setName(""); } }}
              className="w-full rounded-md border border-line bg-paper px-2.5 py-1.5 text-sm"
            />
            {error && <p role="alert" className="mt-1 text-xs text-danger-text">{error}</p>}
            <div className="mt-1.5 flex gap-2">
              <button disabled={busy || !name.trim()} className="rounded-md bg-accent px-2.5 py-1 text-xs font-medium text-accent-ink disabled:opacity-50">Create</button>
              <button type="button" onClick={() => { setAdding(false); setName(""); setError(null); }} className="rounded-md px-2.5 py-1 text-xs text-muted hover:bg-hover">Cancel</button>
            </div>
          </form>
        ) : (
          <button onClick={() => setAdding(true)} className="flex w-full items-center gap-2 rounded-md px-2.5 py-1.5 text-sm text-muted hover:bg-hover hover:text-ink">
            <Plus size={16} aria-hidden="true" /> New project
          </button>
        )}
    </div>
  );

  return (
    <div className="md:w-56 md:shrink-0">
      {/* Mobile: compact select */}
      <div className="md:hidden">
        <label className="sr-only" htmlFor="project-switch">Browse</label>
        <select
          id="project-switch"
          value={activeProjectId ? String(activeProjectId) : "all"}
          onChange={(e) => nav(e.target.value === "all" ? "/" : `/projects/${e.target.value}`)}
          className="w-full rounded-md border border-line bg-paper px-3 py-2 text-sm"
        >
          <option value="all">All documents</option>
          {(projects ?? []).map((p) => <option key={p.id} value={p.id}>Project: {p.name}</option>)}
        </select>
      </div>

      {/* Desktop sidebar */}
      <nav aria-label="Projects" className="hidden md:block">
        <NavLink to="/" end className={link}>
          <FileStack size={16} aria-hidden="true" className="text-muted" /> All documents
        </NavLink>
        <h2 className="mb-1 mt-6 px-2.5 text-xs font-semibold uppercase tracking-wide text-muted">Projects</h2>
        {projects === null ? (
          <p className="px-2.5 py-1 text-sm text-muted">Loading…</p>
        ) : projects.length === 0 ? (
          <p className="px-2.5 py-1 text-sm text-muted">No projects yet.</p>
        ) : (
          <ul>
            {projects.map((p) => (
              <li key={p.id}>
                <NavLink to={`/projects/${p.id}`} className={link}>
                  <span aria-hidden="true" className={`h-2 w-2 shrink-0 rounded-full ${dot[p.my_role]}`} />
                  <span className="min-w-0 flex-1 truncate">{p.name}</span>
                  <span className="sr-only">{roleLabel[p.my_role]}</span>
                </NavLink>
              </li>
            ))}
          </ul>
        )}
      </nav>
      {addUi}
    </div>
  );
}
