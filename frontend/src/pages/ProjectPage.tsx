import { useCallback, useEffect, useRef, useState } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import { Users } from "lucide-react";
import AppHeader from "../components/AppHeader";
import Avatar from "../components/Avatar";
import { Row, Section } from "../components/DocList";
import ImportButton from "../components/ImportButton";
import ProjectMembersDialog from "../components/ProjectMembersDialog";
import Sidebar from "../components/Sidebar";
import { ApiError, api, friendlyError } from "../lib/api";
import type { DocSummary, ProjectDetail } from "../lib/types";

export default function ProjectPage() {
  const id = Number(useParams().id);
  const nav = useNavigate();
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [notFound, setNotFound] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [membersOpen, setMembersOpen] = useState(false);
  const [creating, setCreating] = useState(false);
  const membersBtn = useRef<HTMLButtonElement>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const p = await api.getProject(id);
      setProject(p);
      setName(p.name);
      setNotFound(false);
    } catch (e) {
      if (e instanceof ApiError && (e.status === 404 || e.status === 403)) setNotFound(true);
      else setError(friendlyError(e));
    }
  }, [id]);
  useEffect(() => { setProject(null); setNotFound(false); void load(); }, [load]);

  const isOwner = project?.my_role === "owner";
  const canWrite = project?.my_role === "owner" || project?.my_role === "editor";

  async function commitName() {
    if (!project || !isOwner) return;
    const n = name.trim();
    if (!n) { setName(project.name); return; }
    if (n === project.name) return;
    setActionError(null);
    try { await api.renameProject(project.id, n); setProject({ ...project, name: n }); } catch (e) { setActionError(friendlyError(e)); setName(project.name); }
  }
  async function createDoc() {
    setCreating(true);
    setActionError(null);
    try { nav(`/documents/${(await api.createDoc(undefined, id)).id}`); } catch (e) { setActionError(friendlyError(e)); setCreating(false); }
  }
  async function removeDoc(d: DocSummary) {
    if (!window.confirm(`Delete "${d.title}"? This can't be undone.`)) return;
    setActionError(null);
    try { await api.deleteDoc(d.id); await load(); } catch (e) { setActionError(friendlyError(e)); }
  }
  async function deleteProject() {
    if (!project) return;
    if (!window.confirm(`Delete project "${project.name}"? Its documents are kept and move back to their owners' lists.`)) return;
    try { await api.deleteProject(project.id); nav("/"); } catch (e) { setActionError(friendlyError(e)); }
  }

  let body: React.ReactNode;
  if (notFound) {
    body = (
      <div className="py-16 text-center">
        <h1 className="mb-2 text-xl font-semibold">Project not found</h1>
        <p className="mb-4 text-sm text-muted">It may have been deleted, or you don't have access.</p>
        <Link to="/" className="text-accent-text underline">Back to documents</Link>
      </div>
    );
  } else if (error) {
    body = (
      <div role="alert" className="rounded-xl border border-danger-text/30 bg-danger-soft p-6 text-center text-sm text-danger-text">
        {error} <button onClick={load} className="ml-2 underline">Retry</button>
      </div>
    );
  } else if (!project) {
    body = <p className="py-10 text-center text-sm text-muted">Loading project…</p>;
  } else {
    const people = [project.owner, ...project.members.map((m) => m.user)];
    body = (
      <>
        <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
          <div className="min-w-0 flex-1 basis-56">
            <input
              aria-label="Project name"
              value={name}
              readOnly={!isOwner}
              maxLength={120}
              onChange={(e) => setName(e.target.value)}
              onBlur={() => void commitName()}
              onKeyDown={(e) => { if (e.key === "Enter") { e.preventDefault(); (e.target as HTMLInputElement).blur(); } }}
              className="w-full rounded-md border border-transparent bg-transparent px-1 py-0.5 text-2xl font-semibold tracking-tight hover:border-line focus:border-accent read-only:hover:border-transparent"
            />
            <p className="mt-1 px-1 text-sm text-muted">
              {isOwner ? "You own this project" : `Owned by ${project.owner.name} · you can ${canWrite ? "edit" : "view"}`}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <button
              ref={membersBtn}
              onClick={() => setMembersOpen(true)}
              className="flex items-center gap-2 rounded-md border border-line bg-paper px-3 py-2 text-sm font-medium hover:bg-hover"
            >
              <span className="flex -space-x-1.5" aria-hidden="true">
                {people.slice(0, 3).map((u) => <span key={u.id} className="rounded-full ring-2 ring-paper"><Avatar name={u.name} size={22} /></span>)}
              </span>
              <Users size={16} aria-hidden="true" className="text-muted" /> Members
            </button>
            {canWrite && <ImportButton projectId={id} onImported={(d) => nav(`/documents/${d.id}`)} />}
            {canWrite && (
              <button onClick={createDoc} disabled={creating} className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-ink hover:opacity-90 disabled:opacity-60">
                {creating ? "Creating…" : "New document"}
              </button>
            )}
          </div>
        </div>

        {actionError && <p role="alert" className="mb-4 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{actionError}</p>}

        <Section title="Project documents" count={project.documents.length} empty={canWrite ? "No documents in this project yet. Create one or import a file." : "No documents in this project yet."}>
          {project.documents.map((d) => (
            <Row key={d.id} doc={d} shared={d.my_role !== "owner"} onDelete={d.my_role === "owner" ? removeDoc : undefined} />
          ))}
        </Section>

        {isOwner && (
          <div className="mt-10 border-t border-line pt-4">
            <button onClick={() => void deleteProject()} className="rounded-md border border-danger-text/40 px-3 py-1.5 text-sm text-danger-text hover:bg-danger-soft">
              Delete project
            </button>
            <p className="mt-1 text-xs text-muted">Documents are kept; they just leave the project.</p>
          </div>
        )}

        {membersOpen && (
          <ProjectMembersDialog
            projectId={project.id}
            owner={project.owner}
            members={project.members}
            canManage={!!isOwner}
            onChanged={() => void load()}
            onClose={() => { setMembersOpen(false); requestAnimationFrame(() => membersBtn.current?.focus()); }}
          />
        )}
      </>
    );
  }

  return (
    <div className="min-h-screen">
      <AppHeader />
      <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8 md:flex-row md:gap-10">
        <Sidebar activeProjectId={id} />
        <main className="min-w-0 flex-1">{body}</main>
      </div>
    </div>
  );
}
