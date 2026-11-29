import { useEffect, useState } from "react";
import { api, friendlyError } from "../lib/api";
import type { Document, ProjectRef, ProjectSummary } from "../lib/types";

/** Owner-only select to put a document in (or take it out of) a project. Lives in the More menu. */
export default function MoveToProject({
  docId, current, onMoved,
}: { docId: number; current: ProjectRef | null; onMoved: (d: Document) => void }) {
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let alive = true;
    api.listProjects().then((p) => { if (alive) setProjects(p.filter((x) => x.my_role !== "viewer")); }).catch(() => { if (alive) setProjects([]); });
    return () => { alive = false; };
  }, []);

  async function change(value: string) {
    setError(null);
    try { onMoved(await api.moveDoc(docId, value ? Number(value) : null)); } catch (e) { setError(friendlyError(e)); }
  }

  if (projects === null || (projects.length === 0 && !current)) return null;
  const options = projects.some((p) => p.id === current?.id) || !current ? projects : [{ id: current.id, name: current.name }, ...projects];
  return (
    <div className="border-b border-line px-3 pb-2 pt-1.5">
      <label htmlFor="move-project" className="mb-1 block text-xs text-muted">Project</label>
      <select
        id="move-project"
        aria-label="Move to project"
        title="Move to project"
        value={current ? String(current.id) : ""}
        onChange={(e) => void change(e.target.value)}
        className={`w-full rounded-md border bg-paper px-2 py-1.5 text-sm ${error ? "border-danger-text" : "border-line"}`}
      >
        <option value="">No project</option>
        {options.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
      </select>
      {error && <p role="alert" className="mt-1 text-xs text-danger-text">{error}</p>}
    </div>
  );
}
