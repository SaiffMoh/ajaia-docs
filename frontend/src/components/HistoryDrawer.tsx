import { useEffect, useRef, useState } from "react";
import { X } from "lucide-react";
import { ApiError, api, friendlyError } from "../lib/api";
import { relativeTime } from "../lib/format";
import type { Document, VersionDetail, VersionSummary } from "../lib/types";

interface Props {
  docId: number;
  canRestore: boolean;
  currentVersion: () => number;
  hasUnsaved: () => boolean;
  onClose: () => void;
  onRestored: (d: Document) => void;
  onConflict: (current: Document) => void;
}

const FOCUSABLE = 'button:not(:disabled), [tabindex]:not([tabindex="-1"])';

export default function HistoryDrawer({ docId, canRestore, currentVersion, hasUnsaved, onClose, onRestored, onConflict }: Props) {
  const [items, setItems] = useState<VersionSummary[] | null>(null);
  const [selected, setSelected] = useState<VersionDetail | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState(false);
  const box = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let alive = true;
    api.listVersions(docId).then((v) => { if (alive) setItems(v); }).catch((e) => { if (alive) { setError(friendlyError(e)); setItems([]); } });
    return () => { alive = false; };
  }, [docId]);

  useEffect(() => {
    box.current?.querySelector<HTMLElement>("button")?.focus();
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

  async function preview(v: VersionSummary) {
    setError(null);
    try { setSelected(await api.getVersion(docId, v.id)); } catch (e) { setError(friendlyError(e)); }
  }

  async function restore() {
    if (!selected) return;
    setConfirming(false);
    setBusy(true);
    setError(null);
    try {
      onRestored(await api.restoreVersion(docId, selected.id, currentVersion()));
      onClose();
    } catch (e) {
      if (e instanceof ApiError && e.code === "VERSION_CONFLICT" && e.details.current) {
        onConflict(e.details.current as unknown as Document);
        onClose();
      } else setError(friendlyError(e));
    } finally { setBusy(false); }
  }

  return (
    <div className="fade-in fixed inset-0 z-30 flex justify-end bg-black/30" onMouseDown={(e) => { if (e.target === e.currentTarget) onClose(); }}>
      <div ref={box} role="dialog" aria-modal="true" aria-labelledby="history-title" className="drawer-in flex h-full w-full flex-col border-l border-line bg-paper shadow-2xl sm:max-w-md">
        <div className="flex items-center justify-between border-b border-line px-4 py-3">
          <h2 id="history-title" className="text-lg font-semibold">Version history</h2>
          <button onClick={onClose} aria-label="Close" className="grid h-8 w-8 place-items-center rounded-md text-muted hover:bg-hover"><X size={18} aria-hidden="true" /></button>
        </div>
        {error && <p role="alert" className="m-3 rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}
        <div className="grid min-h-0 flex-1 grid-rows-[minmax(0,40%)_minmax(0,1fr)]">
          <div className="overflow-y-auto border-b border-line">
            {items === null ? <p className="p-4 text-sm text-muted">Loading…</p>
              : items.length === 0 ? <p className="p-4 text-sm text-muted">No earlier versions yet.</p>
              : (
                <ul>
                  {items.map((v, i) => (
                    <li key={v.id}>
                      <button
                        onClick={() => { setConfirming(false); void preview(v); }}
                        aria-current={selected?.id === v.id}
                        className={`flex w-full items-center justify-between gap-2 px-4 py-2.5 text-left hover:bg-hover ${selected?.id === v.id ? "bg-accent-soft" : ""}`}
                      >
                        <span className="min-w-0">
                          <span className="block truncate text-sm font-medium">{relativeTime(v.created_at)}</span>
                          <span className="block truncate text-xs text-muted">{v.created_by?.name ?? "Unknown"}</span>
                        </span>
                        {i === 0 && <span className="rounded-full bg-accent-soft px-2 py-0.5 text-xs font-medium text-accent-text">Current</span>}
                      </button>
                    </li>
                  ))}
                </ul>
              )}
          </div>
          <div className="flex min-h-0 flex-col">
            {selected ? (
              <>
                <div className="flex items-center justify-between gap-2 px-4 py-2">
                  <span className="truncate text-sm font-medium">{selected.title}</span>
                  {canRestore && (
                    <button onClick={() => (hasUnsaved() ? setConfirming(true) : void restore())} disabled={busy} className="shrink-0 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-ink hover:opacity-90 disabled:opacity-60">
                      {busy ? "Restoring…" : "Restore this version"}
                    </button>
                  )}
                </div>
                {confirming && (
                  <div role="alert" className="mx-4 mb-2 rounded-md bg-warning-soft px-3 py-2 text-sm text-warning-text">
                    <p className="mb-2">You have unsaved changes. Restoring will replace them. Restore anyway?</p>
                    <div className="flex gap-2">
                      <button onClick={() => void restore()} className="rounded-md bg-warning px-3 py-1 text-accent-ink hover:opacity-90">Restore</button>
                      <button onClick={() => setConfirming(false)} className="rounded-md border border-warning-text/40 bg-paper px-3 py-1 hover:bg-hover">Cancel</button>
                    </div>
                  </div>
                )}
                <div className="min-h-0 flex-1 overflow-y-auto px-4 pb-4">
                  <div className="ProseMirror" aria-label="Version preview" dangerouslySetInnerHTML={{ __html: selected.content_html }} />
                </div>
              </>
            ) : <p className="p-4 text-sm text-muted">Select a version to preview it.</p>}
          </div>
        </div>
      </div>
    </div>
  );
}
