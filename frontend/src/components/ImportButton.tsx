import { useRef, useState } from "react";
import { api, friendlyError } from "../lib/api";
import type { Document } from "../lib/types";

export default function ImportButton({ onImported, projectId }: { onImported: (d: Document) => void; projectId?: number }) {
  const input = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function onFile(file: File | undefined) {
    if (!file) return;
    setBusy(true);
    setError(null);
    try {
      onImported(await api.importDoc(file, projectId));
    } catch (e) {
      setError(friendlyError(e));
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  return (
    <div className="flex flex-col items-start gap-1">
      <input
        ref={input}
        type="file"
        accept=".txt,.md,.docx"
        className="sr-only"
        aria-label="Import file"
        tabIndex={-1}
        onChange={(e) => onFile(e.target.files?.[0])}
      />
      <button
        onClick={() => input.current?.click()}
        disabled={busy}
        className="rounded-md border border-line bg-paper px-4 py-2 text-sm font-medium hover:bg-hover disabled:opacity-60"
      >
        {busy ? "Importing…" : "Import file"}
      </button>
      <span className="text-xs text-muted">Supported: .txt, .md, .docx up to 5 MB</span>
      {error && <p role="alert" className="max-w-xs rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">{error}</p>}
    </div>
  );
}
