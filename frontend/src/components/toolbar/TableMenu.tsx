import { useRef, useState } from "react";
import type { Editor } from "@tiptap/react";
import { Table2 } from "lucide-react";
import FloatingPanel from "./FloatingPanel";

export default function TableMenu({ editor }: { editor: Editor }) {
  const [open, setOpen] = useState(false);
  const btn = useRef<HTMLButtonElement>(null);
  const inTable = editor.isActive("table");
  const c = () => editor.chain().focus();
  const items: { label: string; fn: () => void; needsTable: boolean }[] = [
    { label: "Insert table (3×3)", fn: () => c().insertTable({ rows: 3, cols: 3, withHeaderRow: true }).run(), needsTable: false },
    { label: "Add row below", fn: () => c().addRowAfter().run(), needsTable: true },
    { label: "Add column right", fn: () => c().addColumnAfter().run(), needsTable: true },
    { label: "Delete row", fn: () => c().deleteRow().run(), needsTable: true },
    { label: "Delete column", fn: () => c().deleteColumn().run(), needsTable: true },
    { label: "Delete table", fn: () => c().deleteTable().run(), needsTable: true },
  ];
  return (
    <>
      <button
        ref={btn} type="button" aria-label="Table" title="Table" aria-haspopup="menu" aria-expanded={open}
        onMouseDown={(e) => e.preventDefault()} onClick={() => setOpen((o) => !o)}
        className={`grid h-8 w-8 shrink-0 place-items-center rounded-md ${inTable ? "bg-accent-soft text-accent-text" : "text-ink hover:bg-hover"}`}
      >
        <Table2 size={17} aria-hidden="true" />
      </button>
      {open && (
        <FloatingPanel anchor={btn.current} onClose={() => setOpen(false)} label="Table" role="menu">
          {items.map((i) => {
            const disabled = i.needsTable && !inTable;
            return (
              <button key={i.label} role="menuitem" type="button" aria-disabled={disabled}
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => { if (disabled) return; i.fn(); setOpen(false); }}
                className={`block w-full rounded px-3 py-1.5 text-left text-sm ${disabled ? "cursor-not-allowed text-muted opacity-50" : "hover:bg-hover"}`}>
                {i.label}
              </button>
            );
          })}
        </FloatingPanel>
      )}
    </>
  );
}
