import { useCallback, useEffect, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { FileText } from "lucide-react";
import Avatar from "../components/Avatar";
import AppHeader from "../components/AppHeader";
import ImportButton from "../components/ImportButton";
import RoleBadge from "../components/RoleBadge";
import { api, friendlyError } from "../lib/api";
import { relativeTime } from "../lib/format";
import type { DocList, DocSummary } from "../lib/types";

function Row({ doc, shared, onDelete }: { doc: DocSummary; shared: boolean; onDelete?: (d: DocSummary) => void }) {
  return (
    <li className="group flex items-center gap-2 border-b border-line last:border-b-0 hover:bg-hover">
      <Link to={`/documents/${doc.id}`} className="flex min-w-0 flex-1 items-center gap-3 px-4 py-3">
        <FileText size={20} aria-hidden="true" className="shrink-0 text-muted" />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{doc.title || "Untitled document"}</span>
          <span className="block truncate text-xs text-muted">
            {shared ? `${doc.owner.name} · ` : ""}Updated {relativeTime(doc.updated_at)}
          </span>
        </span>
        {shared && <Avatar name={doc.owner.name} size={24} />}
        {shared && <RoleBadge role={doc.my_role} />}
      </Link>
      {onDelete && (
        <button
          onClick={() => onDelete(doc)}
          aria-label={`Delete ${doc.title}`}
          className="mr-3 rounded-md px-2 py-1 text-sm text-muted opacity-0 transition-opacity duration-150 hover:bg-danger-soft hover:text-danger-text focus-visible:opacity-100 group-hover:opacity-100 group-focus-within:opacity-100 pointer-coarse:opacity-100"
        >
          Delete
        </button>
      )}
    </li>
  );
}

function Section({ title, empty, children, count }: { title: string; empty: string; children: React.ReactNode; count: number }) {
  return (
    <section className="mb-8" aria-label={title}>
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>
      <div className="overflow-hidden rounded-xl border border-line bg-paper">
        {count === 0 ? <p className="px-4 py-8 text-center text-sm text-muted">{empty}</p> : <ul>{children}</ul>}
      </div>
    </section>
  );
}

export default function DocumentsPage() {
  const nav = useNavigate();
  const [data, setData] = useState<DocList | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [creating, setCreating] = useState(false);

  const load = useCallback(async () => {
    setError(null);
    try { setData(await api.listDocs()); } catch (e) { setError(friendlyError(e)); }
  }, []);
  useEffect(() => { void load(); }, [load]);

  async function create() {
    setCreating(true);
    setActionError(null);
    try { nav(`/documents/${(await api.createDoc()).id}`); } catch (e) { setActionError(friendlyError(e)); setCreating(false); }
  }
  async function remove(d: DocSummary) {
    if (!window.confirm(`Delete "${d.title}"? This can't be undone.`)) return;
    setActionError(null);
    try { await api.deleteDoc(d.id); await load(); } catch (e) { setActionError(friendlyError(e)); }
  }

  return (
    <div className="min-h-screen">
      <AppHeader />
      <main className="mx-auto max-w-4xl px-4 py-8">
        <div className="mb-8 flex flex-wrap items-start justify-between gap-4">
          <h1 className="text-2xl font-semibold tracking-tight">Documents</h1>
          <div className="flex flex-wrap items-start gap-3">
            <ImportButton onImported={(d) => nav(`/documents/${d.id}`)} />
            <button onClick={create} disabled={creating} className="rounded-md bg-accent px-4 py-2 text-sm font-medium text-accent-ink hover:opacity-90 disabled:opacity-60">
              {creating ? "Creating…" : "New document"}
            </button>
          </div>
        </div>

        {actionError && <p role="alert" className="mb-4 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{actionError}</p>}

        {error ? (
          <div role="alert" className="rounded-xl border border-danger-text/30 bg-danger-soft p-6 text-center text-sm text-danger-text">
            {error} <button onClick={load} className="ml-2 underline">Retry</button>
          </div>
        ) : !data ? (
          <p className="py-10 text-center text-sm text-muted">Loading documents…</p>
        ) : (
          <>
            <Section title="My documents" count={data.owned.length} empty="You haven't created any documents yet. Start with “New document” or import a file.">
              {data.owned.map((d) => <Row key={d.id} doc={d} shared={false} onDelete={remove} />)}
            </Section>
            <Section title="Shared with me" count={data.shared.length} empty="Nothing has been shared with you yet.">
              {data.shared.map((d) => <Row key={d.id} doc={d} shared />)}
            </Section>
          </>
        )}
      </main>
    </div>
  );
}
