import { useCallback, useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Row, Section } from "../components/DocList";
import Sidebar from "../components/Sidebar";
import AppHeader from "../components/AppHeader";
import ImportButton from "../components/ImportButton";
import { api, friendlyError } from "../lib/api";
import type { DocList, DocSummary } from "../lib/types";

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
      <div className="mx-auto flex max-w-5xl flex-col gap-6 px-4 py-8 md:flex-row md:gap-10">
      <Sidebar />
      <main className="min-w-0 flex-1">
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
    </div>
  );
}
