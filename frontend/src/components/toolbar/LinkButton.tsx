import { useRef, useState } from "react";
import type { Editor } from "@tiptap/react";
import { Link2 } from "lucide-react";
import FloatingPanel from "./FloatingPanel";

const SAFE = /^(https?:\/\/|mailto:)/i;

function normalize(raw: string): string | null {
  const v = raw.trim();
  if (!v) return null;
  if (SAFE.test(v)) return v;
  if (/^[a-z][a-z0-9+.-]*:/i.test(v)) return null; // other schemes (javascript:, data:) rejected
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? `mailto:${v}` : `https://${v}`;
}

export default function LinkButton({ editor }: { editor: Editor }) {
  const [open, setOpen] = useState(false);
  const [url, setUrl] = useState("");
  const [err, setErr] = useState(false);
  const btn = useRef<HTMLButtonElement>(null);
  const active = editor.isActive("link");

  function toggle() {
    setUrl((editor.getAttributes("link").href as string | undefined) ?? "");
    setErr(false);
    setOpen((o) => !o);
  }
  function apply() {
    const href = normalize(url);
    if (!href) { setErr(true); return; }
    editor.chain().focus().extendMarkRange("link").setLink({ href }).run();
    setOpen(false);
  }
  function remove() {
    editor.chain().focus().extendMarkRange("link").unsetLink().run();
    setOpen(false);
  }
  return (
    <>
      <button
        ref={btn} type="button" aria-label="Link" title="Link"
        aria-haspopup="dialog" aria-expanded={open} aria-pressed={active}
        onMouseDown={(e) => e.preventDefault()} onClick={toggle}
        className={`grid h-8 w-8 shrink-0 place-items-center rounded-md ${active ? "bg-accent-soft text-accent-text" : "text-ink hover:bg-hover"}`}
      >
        <Link2 size={17} aria-hidden="true" />
      </button>
      {open && (
        <FloatingPanel anchor={btn.current} onClose={() => setOpen(false)} label="Edit link">
          <form className="flex w-72 max-w-[calc(100vw-1rem)] flex-col gap-2 p-2" onSubmit={(e) => { e.preventDefault(); apply(); }}>
            <label className="text-xs text-muted" htmlFor="link-url">Link URL</label>
            <input id="link-url" autoFocus value={url} onChange={(e) => { setUrl(e.target.value); setErr(false); }}
              placeholder="https://example.com" inputMode="url"
              aria-invalid={err} className="rounded-md border border-line bg-paper px-2 py-1.5 text-sm" />
            {err && <p role="alert" className="text-xs text-danger-text">Enter a valid http(s) or mailto link.</p>}
            <div className="flex gap-2">
              <button type="submit" className="rounded-md bg-accent px-3 py-1.5 text-sm font-medium text-accent-ink">{active ? "Update" : "Apply"}</button>
              {active && <button type="button" onClick={remove} className="rounded-md border border-line px-3 py-1.5 text-sm hover:bg-hover">Remove</button>}
            </div>
          </form>
        </FloatingPanel>
      )}
    </>
  );
}
