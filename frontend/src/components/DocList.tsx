import { Link } from "react-router-dom";
import { FileText } from "lucide-react";
import Avatar from "./Avatar";
import RoleBadge from "./RoleBadge";
import { relativeTime } from "../lib/format";
import type { DocSummary } from "../lib/types";

const roleStyle = { owner: "bg-hover text-muted", editor: "bg-accent-soft text-accent-text", viewer: "bg-warning-soft text-warning-text" } as const;

/** Badge describing the role and how access comes about. */
function AccessBadge({ doc }: { doc: DocSummary }) {
  if (doc.my_role === "owner" || !doc.access_via || doc.access_via === "owner") return <RoleBadge role={doc.my_role} />;
  const role = doc.my_role === "editor" ? "Editor" : "Viewer";
  const via = doc.access_via === "project" ? `via project ${doc.project?.name ?? ""}`.trim() : "shared directly";
  return (
    <span className={`inline-block max-w-[14rem] truncate rounded-full px-2 py-0.5 text-xs font-medium ${roleStyle[doc.my_role]}`} title={`${role} · ${via}`}>
      {role} · {via}
    </span>
  );
}

export function Row({ doc, shared, onDelete }: { doc: DocSummary; shared: boolean; onDelete?: (d: DocSummary) => void }) {
  return (
    <li className="group flex items-center gap-2 border-b border-line last:border-b-0 hover:bg-hover">
      <Link to={`/documents/${doc.id}`} className="flex min-w-0 flex-1 items-center gap-3 px-4 py-3">
        <FileText size={20} aria-hidden="true" className="shrink-0 text-muted" />
        <span className="min-w-0 flex-1">
          <span className="block truncate font-medium">{doc.title || "Untitled document"}</span>
          <span className="block truncate text-xs text-muted">
            {shared ? `${doc.owner.name} · ` : ""}
            {!shared && doc.project ? `${doc.project.name} · ` : ""}Updated {relativeTime(doc.updated_at)}
          </span>
        </span>
        {shared && <Avatar name={doc.owner.name} size={24} />}
        {shared && <AccessBadge doc={doc} />}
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

export function Section({ title, empty, children, count }: { title: string; empty: string; children: React.ReactNode; count: number }) {
  return (
    <section className="mb-8" aria-label={title}>
      <h2 className="mb-2 text-sm font-semibold uppercase tracking-wide text-muted">{title}</h2>
      <div className="overflow-hidden rounded-xl border border-line bg-paper">
        {count === 0 ? <p className="px-4 py-8 text-center text-sm text-muted">{empty}</p> : <ul>{children}</ul>}
      </div>
    </section>
  );
}
