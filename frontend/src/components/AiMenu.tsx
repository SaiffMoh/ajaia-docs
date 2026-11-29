import { useCallback, useEffect, useRef, useState } from "react";
import type { Editor } from "@tiptap/react";
import { Sparkles } from "lucide-react";
import { useAiStatus } from "../hooks/useAiStatus";
import { ApiError, api } from "../lib/api";
import type { AiAction, Role } from "../lib/types";
import AiResultPanel, { type AiPanelState } from "./AiResultPanel";

const MAX_CHARS = 12000; // mirrors backend AI_MAX_INPUT_CHARS default

interface Props { editor: Editor | null; docId: number; role: Role }

const ITEMS: { action: AiAction; label: string; needsSelection: boolean; write: boolean }[] = [
  { action: "summarize", label: "Summarize document", needsSelection: false, write: false },
  { action: "improve", label: "Improve selection", needsSelection: true, write: true },
  { action: "shorter", label: "Make shorter", needsSelection: true, write: true },
  { action: "continue", label: "Continue writing", needsSelection: false, write: true },
];

interface PanelData { action: AiAction; state: AiPanelState; note: string | null; provider: string | null }

export default function AiMenu({ editor, docId, role }: Props) {
  const status = useAiStatus();
  const canEdit = role !== "viewer";
  const [open, setOpen] = useState(false);
  const [hasSel, setHasSel] = useState(false);
  const [panel, setPanel] = useState<PanelData | null>(null);
  const wrap = useRef<HTMLDivElement>(null);
  const abort = useRef<AbortController | null>(null);
  const range = useRef<{ from: number; to: number }>({ from: 0, to: 0 });
  const last = useRef<AiAction>("summarize");

  const available = status?.available === true;

  // Track whether there is a selection (enables selection actions).
  useEffect(() => {
    if (!editor) return;
    const upd = () => setHasSel(!editor.state.selection.empty);
    upd();
    editor.on("selectionUpdate", upd);
    return () => { editor.off("selectionUpdate", upd); };
  }, [editor]);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => { if (!wrap.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => {
      if (e.key !== "Escape") return;
      e.preventDefault(); // keep this Escape from also discarding the panel
      setOpen(false);
      wrap.current?.querySelector("button")?.focus();
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, [open]);

  useEffect(() => () => abort.current?.abort(), []);

  const discard = useCallback(() => {
    abort.current?.abort();
    abort.current = null;
    setPanel(null);
  }, []);

  const run = useCallback(async (action: AiAction) => {
    if (!editor) return;
    last.current = action;
    abort.current?.abort();
    const ctl = new AbortController();
    abort.current = ctl;

    const { from, to, empty } = editor.state.selection;
    range.current = { from, to };
    const useSel = (action === "improve" || action === "shorter") && !empty;
    let text = useSel ? editor.state.doc.textBetween(from, to, "\n\n") : editor.getText({ blockSeparator: "\n\n" });
    let note: string | null = null;
    if (text.length > MAX_CHARS) {
      text = text.slice(0, MAX_CHARS);
      note = `Your text is long, so only the first ${MAX_CHARS.toLocaleString()} characters were sent to AI.`;
    }
    if (!text.trim()) {
      abort.current = null;
      setPanel({ action, note: null, provider: null, state: { phase: "error", code: "EMPTY", message: "There's no text to work with yet." } });
      return;
    }
    setPanel({ action, note, provider: null, state: { phase: "loading" } });
    try {
      const result = await api.aiAssist({ document_id: docId, action, text }, ctl.signal);
      if (ctl.signal.aborted) return;
      setPanel({ action, note, provider: result.provider, state: { phase: "done", result } });
    } catch (e) {
      if (ctl.signal.aborted) return;
      const err = e instanceof ApiError ? e : null;
      setPanel({ action, note, provider: null, state: { phase: "error", code: err?.code ?? "UNKNOWN", message: err?.message ?? "" } });
    } finally {
      if (abort.current === ctl) abort.current = null;
    }
  }, [editor, docId]);

  const clamp = (n: number) => Math.max(0, Math.min(n, editor?.state.doc.content.size ?? 0));

  function insert() {
    if (!editor || !panel || panel.state.phase !== "done") return;
    const pos = panel.action === "summarize" ? 0 : clamp(range.current.to);
    editor.chain().focus().insertContentAt(pos, panel.state.result.html).run();
    discard();
  }
  function replace() {
    if (!editor || !panel || panel.state.phase !== "done") return;
    editor.chain().focus().insertContentAt({ from: clamp(range.current.from), to: clamp(range.current.to) }, panel.state.result.html).run();
    discard();
  }

  const unavailableMsg = status && !available ? `AI assist isn't available right now${status.reason ? `: ${status.reason}` : ""}` : null;
  const items = ITEMS.filter((i) => canEdit || !i.write);

  return (
    <div ref={wrap} className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-label="AI assist"
        title={unavailableMsg ?? "AI assist"}
        className={`inline-flex items-center gap-1.5 rounded-md border border-line bg-paper px-3 py-1.5 text-sm hover:bg-hover ${unavailableMsg ? "text-muted opacity-70" : ""}`}
      >
        <Sparkles size={14} aria-hidden className={unavailableMsg ? "" : "text-accent"} />
        AI
      </button>
      {open && (
        <div role="menu" aria-label="AI assist" className="pop-in absolute right-0 z-20 mt-1 w-64 overflow-hidden rounded-md border border-line bg-paper shadow-lg">
          {unavailableMsg ? (
            <p role="menuitem" tabIndex={0} className="px-3 py-3 text-sm text-muted">{unavailableMsg}</p>
          ) : (
            items.map((i) => {
              const disabled = !editor || (i.needsSelection && !hasSel);
              return (
                <button
                  key={i.action}
                  role="menuitem"
                  aria-disabled={disabled}
                  onClick={() => { if (disabled) return; setOpen(false); void run(i.action); }}
                  className={`block w-full px-3 py-2 text-left text-sm ${disabled ? "cursor-not-allowed text-muted opacity-60" : "hover:bg-hover"}`}
                >
                  {i.label}
                  {disabled && i.needsSelection && <span className="block text-xs">Select some text first</span>}
                </button>
              );
            })
          )}
          {!unavailableMsg && !canEdit && <p className="border-t border-line px-3 py-2 text-xs text-muted">View only: summaries only.</p>}
        </div>
      )}
      {panel && (
        <AiResultPanel
          action={panel.action}
          state={panel.state}
          note={panel.note}
          provider={panel.provider}
          canInsert={canEdit}
          canReplace={canEdit && (panel.action === "improve" || panel.action === "shorter") && range.current.to > range.current.from}
          onInsert={insert}
          onReplace={replace}
          onRetry={() => void run(last.current)}
          onDiscard={discard}
        />
      )}
    </div>
  );
}
