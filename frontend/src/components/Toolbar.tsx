import type { Editor } from "@tiptap/react";
import { useEditorState } from "@tiptap/react";
import {
  Bold, Heading1, Heading2, Heading3, Italic, List, ListOrdered, Pilcrow, Redo2, Underline, Undo2, type LucideIcon,
} from "lucide-react";

interface Btn {
  label: string;
  shortcut?: string;
  icon: LucideIcon;
  run: (e: Editor) => void;
  active?: (e: Editor) => boolean;
  disabled?: (e: Editor) => boolean;
}

const mod = typeof navigator !== "undefined" && /Mac/i.test(navigator.platform) ? "⌘" : "Ctrl+";

const groups: Btn[][] = [
  [
    { label: "Undo", shortcut: `${mod}Z`, icon: Undo2, run: (e) => e.chain().focus().undo().run(), disabled: (e) => !e.can().undo() },
    { label: "Redo", shortcut: `${mod}Shift+Z`, icon: Redo2, run: (e) => e.chain().focus().redo().run(), disabled: (e) => !e.can().redo() },
  ],
  [
    { label: "Paragraph", shortcut: `${mod}Alt+0`, icon: Pilcrow, run: (e) => e.chain().focus().setParagraph().run(), active: (e) => e.isActive("paragraph") },
    { label: "Heading 1", shortcut: `${mod}Alt+1`, icon: Heading1, run: (e) => e.chain().focus().toggleHeading({ level: 1 }).run(), active: (e) => e.isActive("heading", { level: 1 }) },
    { label: "Heading 2", shortcut: `${mod}Alt+2`, icon: Heading2, run: (e) => e.chain().focus().toggleHeading({ level: 2 }).run(), active: (e) => e.isActive("heading", { level: 2 }) },
    { label: "Heading 3", shortcut: `${mod}Alt+3`, icon: Heading3, run: (e) => e.chain().focus().toggleHeading({ level: 3 }).run(), active: (e) => e.isActive("heading", { level: 3 }) },
  ],
  [
    { label: "Bold", shortcut: `${mod}B`, icon: Bold, run: (e) => e.chain().focus().toggleBold().run(), active: (e) => e.isActive("bold") },
    { label: "Italic", shortcut: `${mod}I`, icon: Italic, run: (e) => e.chain().focus().toggleItalic().run(), active: (e) => e.isActive("italic") },
    { label: "Underline", shortcut: `${mod}U`, icon: Underline, run: (e) => e.chain().focus().toggleUnderline().run(), active: (e) => e.isActive("underline") },
  ],
  [
    { label: "Bullet list", shortcut: `${mod}Shift+8`, icon: List, run: (e) => e.chain().focus().toggleBulletList().run(), active: (e) => e.isActive("bulletList") },
    { label: "Numbered list", shortcut: `${mod}Shift+7`, icon: ListOrdered, run: (e) => e.chain().focus().toggleOrderedList().run(), active: (e) => e.isActive("orderedList") },
  ],
];

export default function Toolbar({ editor }: { editor: Editor }) {
  // Re-render on selection / content changes so active states stay accurate.
  useEditorState({ editor, selector: (s) => ({ t: s.transactionNumber }) });
  return (
    <div role="toolbar" aria-label="Formatting" className="fade-x scroll-quiet flex items-center gap-1 overflow-x-auto whitespace-nowrap">
      {groups.map((g, gi) => (
        <div key={gi} className="flex shrink-0 items-center gap-0.5">
          {gi > 0 && <span aria-hidden="true" className="mx-1.5 h-5 w-px bg-line" />}
          {g.map((b) => {
            const active = b.active?.(editor) ?? false;
            const Icon = b.icon;
            return (
              <button
                key={b.label}
                type="button"
                aria-label={b.label}
                aria-pressed={b.active ? active : undefined}
                title={b.shortcut ? `${b.label} (${b.shortcut})` : b.label}
                disabled={b.disabled?.(editor)}
                onMouseDown={(ev) => ev.preventDefault()}
                onClick={() => b.run(editor)}
                className={`grid h-8 w-8 place-items-center rounded-md disabled:opacity-35 ${
                  active ? "bg-accent-soft text-accent-text" : "text-ink hover:bg-hover"
                }`}
              >
                <Icon size={17} strokeWidth={active ? 2.4 : 2} aria-hidden="true" />
              </button>
            );
          })}
        </div>
      ))}
    </div>
  );
}
