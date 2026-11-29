import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { Check, Copy, CornerDownRight, Replace, RotateCw, Sparkles, X } from "lucide-react";
import type { AiAction, AiAssistResponse } from "../lib/types";

export type AiPanelState =
  | { phase: "loading" }
  | { phase: "done"; result: AiAssistResponse }
  | { phase: "error"; code: string; message: string };

export const ACTION_LABEL: Record<AiAction, string> = {
  summarize: "Summary",
  improve: "Improved selection",
  shorter: "Shorter version",
  continue: "Continuation",
};

interface Props {
  action: AiAction;
  state: AiPanelState;
  note: string | null;
  provider: string | null;
  canInsert: boolean;
  canReplace: boolean;
  onInsert: () => void;
  onReplace: () => void;
  onRetry: () => void;
  onDiscard: () => void;
}

const btn = "inline-flex items-center gap-1.5 rounded-md border border-line bg-paper px-3 py-1.5 text-sm hover:bg-hover";
const btnPrimary = "inline-flex items-center gap-1.5 rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-ink hover:opacity-90";

function errorText(code: string, message: string): string {
  switch (code) {
    case "AI_NOT_CONFIGURED": return "AI assist isn't set up on this server yet.";
    case "AI_UNAVAILABLE": return "AI assist is temporarily unavailable (provider limits or credits). Your document is unaffected.";
    case "AI_RATE_LIMITED": return "Too many AI requests. Try again in a minute.";
    case "AI_INPUT_TOO_LARGE": return "That text is too long for AI assist. Select a smaller part and try again.";
    case "NETWORK_ERROR": return "Can't reach the server. Check your connection and retry.";
    case "EMPTY": return message;
    default: return message || "AI assist hit a problem. Your document is unaffected.";
  }
}

export default function AiResultPanel({ action, state, note, provider, canInsert, canReplace, onInsert, onReplace, onRetry, onDiscard }: Props) {
  const [top, setTop] = useState(64);
  const [copied, setCopied] = useState(false);

  // Sit just under the sticky header.
  useEffect(() => {
    const place = () => {
      const h = document.querySelector("header");
      setTop(Math.round((h?.getBoundingClientRect().bottom ?? 56) + 8));
    };
    place();
    window.addEventListener("resize", place);
    window.addEventListener("scroll", place, { passive: true });
    return () => { window.removeEventListener("resize", place); window.removeEventListener("scroll", place); };
  }, []);

  // Escape discards, wherever focus is (the editor stays editable meanwhile).
  useEffect(() => {
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape" && !e.defaultPrevented) onDiscard(); };
    document.addEventListener("keydown", esc);
    return () => document.removeEventListener("keydown", esc);
  }, [onDiscard]);

  async function copy() {
    if (state.phase !== "done") return;
    const html = state.result.html;
    const text = new DOMParser().parseFromString(html, "text/html").body.textContent ?? html;
    try {
      if (typeof ClipboardItem !== "undefined" && navigator.clipboard?.write) {
        await navigator.clipboard.write([new ClipboardItem({
          "text/html": new Blob([html], { type: "text/html" }),
          "text/plain": new Blob([text], { type: "text/plain" }),
        })]);
      } else {
        await navigator.clipboard.writeText(text);
      }
      setCopied(true);
      window.setTimeout(() => setCopied(false), 1500);
    } catch { /* clipboard blocked: nothing to do */ }
  }

  const done = state.phase === "done";
  return createPortal(
    <div
      role="region"
      aria-label="AI result"
      aria-busy={state.phase === "loading"}
      style={{ top }}
      className="pop-in fixed inset-x-2 z-30 mx-auto max-w-[640px] overflow-hidden rounded-lg border border-line bg-paper text-ink shadow-lg sm:inset-x-4"
    >
      <div className="flex items-center gap-2 border-b border-line px-3 py-2 text-sm">
        <Sparkles size={14} aria-hidden className="text-accent" />
        <span className="flex-1 font-medium">{ACTION_LABEL[action]}</span>
        <button onClick={onDiscard} aria-label="Discard AI result" className="rounded-md p-1 text-muted hover:bg-hover"><X size={16} aria-hidden /></button>
      </div>

      <div className="max-h-[45vh] overflow-y-auto px-3 py-3" aria-live="polite">
        {note && <p className="mb-2 rounded-md bg-warning-soft px-2.5 py-1.5 text-xs text-warning-text">{note}</p>}
        {state.phase === "loading" && (
          <div role="status">
            <p className="mb-2 text-sm text-muted">{provider ? `Thinking with ${provider}…` : "Thinking…"}</p>
            <div className="ai-shimmer mb-1.5 h-3 w-full rounded" />
            <div className="ai-shimmer mb-1.5 h-3 w-11/12 rounded" />
            <div className="ai-shimmer h-3 w-2/3 rounded" />
          </div>
        )}
        {state.phase === "error" && (
          <div role="alert" className="rounded-md bg-danger-soft px-3 py-2 text-sm text-danger-text">
            {errorText(state.code, state.message)}
          </div>
        )}
        {done && (
          // html is sanitized server-side (nh3 allowlist) before it reaches us.
          <div className="ProseMirror ai-result" dangerouslySetInnerHTML={{ __html: state.result.html }} />
        )}
      </div>

      <div className="flex flex-wrap items-center gap-2 border-t border-line px-3 py-2">
        {done && canInsert && <button onClick={onInsert} className={btnPrimary}><CornerDownRight size={14} aria-hidden />{action === "summarize" ? "Insert at top" : "Insert"}</button>}
        {done && canReplace && <button onClick={onReplace} className={btn}><Replace size={14} aria-hidden />Replace selection</button>}
        {done && <button onClick={() => void copy()} className={btn}>{copied ? <Check size={14} aria-hidden /> : <Copy size={14} aria-hidden />}{copied ? "Copied" : "Copy"}</button>}
        {state.phase === "error" && (state.code === "AI_UNAVAILABLE" || state.code === "NETWORK_ERROR") && (
          <button onClick={onRetry} className={btnPrimary}><RotateCw size={14} aria-hidden />Retry</button>
        )}
        <button onClick={onDiscard} className={btn}>Discard</button>
        {done && <span className="ml-auto text-xs text-muted">via {state.result.provider} · {state.result.model}</span>}
      </div>
      <style>{`
        .ai-shimmer{background:linear-gradient(90deg,var(--hover) 25%,var(--line) 50%,var(--hover) 75%);background-size:200% 100%;animation:ai-shimmer 1.4s linear infinite}
        @keyframes ai-shimmer{from{background-position:200% 0}to{background-position:-200% 0}}
        @media (prefers-reduced-motion: reduce){.ai-shimmer{animation:none}}
        .ai-result.ProseMirror{min-height:0;font-size:1rem;line-height:1.6}
      `}</style>
    </div>,
    document.body,
  );
}
