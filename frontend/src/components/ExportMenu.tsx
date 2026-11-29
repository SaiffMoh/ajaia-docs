import { useEffect, useRef, useState } from "react";
import { download, htmlToMarkdown, safeFilename } from "../lib/format";

export default function ExportMenu({ title, getHtml }: { title: string; getHtml: () => string }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => { if (e.key === "Escape") setOpen(false); };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, [open]);

  const name = safeFilename(title);
  const item = "block w-full px-3 py-2 text-left text-sm hover:bg-hover";
  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-haspopup="menu"
        aria-expanded={open}
        className="rounded-md border border-line bg-paper px-3 py-1.5 text-sm hover:bg-hover"
      >
        Export ▾
      </button>
      {open && (
        <div role="menu" className="pop-in absolute right-0 z-20 mt-1 w-48 overflow-hidden rounded-md border border-line bg-paper shadow-lg">
          <button role="menuitem" className={item} onClick={() => {
            const body = getHtml();
            download(`${name}.html`, `<!doctype html><html><head><meta charset="utf-8"><title>${title.replace(/</g, "&lt;")}</title></head><body>${body}</body></html>`, "text/html");
            setOpen(false);
          }}>Download as HTML</button>
          <button role="menuitem" className={item} onClick={() => {
            download(`${name}.md`, htmlToMarkdown(getHtml()), "text/markdown");
            setOpen(false);
          }}>Download as Markdown</button>
        </div>
      )}
    </div>
  );
}
