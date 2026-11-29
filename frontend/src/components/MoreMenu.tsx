import { useEffect, useRef, useState, type ReactNode } from "react";
import { Download, FileCode2, MoreHorizontal } from "lucide-react";
import { download, htmlToMarkdown, safeFilename } from "../lib/format";
import ThemeToggle from "./ThemeToggle";

/** Overflow menu: move to project (slot), export, theme. */
export default function MoreMenu({ title, getHtml, children }: { title: string; getHtml: () => string; children?: ReactNode }) {
  const [open, setOpen] = useState(false);
  const ref = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const close = (e: MouseEvent) => { if (!ref.current?.contains(e.target as Node)) setOpen(false); };
    const esc = (e: KeyboardEvent) => {
      if (e.key === "Escape") { setOpen(false); ref.current?.querySelector<HTMLElement>("button")?.focus(); }
    };
    document.addEventListener("mousedown", close);
    document.addEventListener("keydown", esc);
    return () => { document.removeEventListener("mousedown", close); document.removeEventListener("keydown", esc); };
  }, [open]);

  const name = safeFilename(title);
  const item = "flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-hover";
  return (
    <div ref={ref} className="relative">
      <button
        onClick={() => setOpen((o) => !o)}
        aria-label="More actions"
        title="More actions"
        aria-haspopup="menu"
        aria-expanded={open}
        className={`grid h-8 w-8 place-items-center rounded-md text-muted hover:bg-hover hover:text-ink ${open ? "bg-hover text-ink" : ""}`}
      >
        <MoreHorizontal size={18} aria-hidden="true" />
      </button>
      {open && (
        <div role="menu" className="pop-in absolute right-0 z-20 mt-1 w-60 overflow-hidden rounded-md border border-line bg-paper py-1 shadow-lg">
          {children}
          <button role="menuitem" className={item} onClick={() => {
            download(`${name}.html`, `<!doctype html><html><head><meta charset="utf-8"><title>${title.replace(/</g, "&lt;")}</title></head><body>${getHtml()}</body></html>`, "text/html");
            setOpen(false);
          }}><FileCode2 size={16} aria-hidden="true" className="text-muted" /> Download as HTML</button>
          <button role="menuitem" className={item} onClick={() => {
            download(`${name}.md`, htmlToMarkdown(getHtml()), "text/markdown");
            setOpen(false);
          }}><Download size={16} aria-hidden="true" className="text-muted" /> Download as Markdown</button>
          <div className="my-1 border-t border-line" />
          <ThemeToggle menu />
        </div>
      )}
    </div>
  );
}
