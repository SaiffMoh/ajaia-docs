import { useEffect, useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { createPortal } from "react-dom";

/** Popover anchored under a button, rendered in a portal so the scrolling toolbar can't clip it. */
export default function FloatingPanel({ anchor, onClose, children, label, role = "dialog" }: {
  anchor: HTMLElement | null; onClose: () => void; children: ReactNode; label: string; role?: "dialog" | "menu";
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [pos, setPos] = useState({ top: 0, left: 0 });

  useLayoutEffect(() => {
    if (!anchor || !ref.current) return;
    const r = anchor.getBoundingClientRect();
    const w = ref.current.offsetWidth;
    setPos({ top: r.bottom + 4, left: Math.max(8, Math.min(r.left, window.innerWidth - w - 8)) });
  }, [anchor]);

  useEffect(() => {
    const down = (e: MouseEvent) => {
      if (!ref.current?.contains(e.target as Node) && !anchor?.contains(e.target as Node)) onClose();
    };
    const key = (e: KeyboardEvent) => { if (e.key === "Escape") { e.preventDefault(); onClose(); anchor?.focus(); } };
    document.addEventListener("mousedown", down);
    document.addEventListener("keydown", key);
    return () => { document.removeEventListener("mousedown", down); document.removeEventListener("keydown", key); };
  }, [anchor, onClose]);

  return createPortal(
    <div ref={ref} role={role} aria-label={label} style={pos} className="pop-in fixed z-40 min-w-44 rounded-md border border-line bg-paper p-1 text-ink shadow-lg">
      {children}
    </div>,
    document.body,
  );
}
