import type { Editor } from "@tiptap/react";
import { useEditorState } from "@tiptap/react";
import {
  AlignCenter, AlignJustify, AlignLeft, AlignRight, Bold, Code2, Heading1, Heading2, Heading3, Highlighter, Italic, List,
  ListChecks, ListOrdered, Minus, Pilcrow, Quote, Redo2, Underline, Undo2, type LucideIcon,
} from "lucide-react";
import { FONT_FAMILIES, FONT_SIZES } from "../lib/editorExtensions";
import LinkButton from "./toolbar/LinkButton";
import TableMenu from "./toolbar/TableMenu";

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
  [
    { label: "Align left", shortcut: `${mod}Shift+L`, icon: AlignLeft, run: (e) => e.chain().focus().setTextAlign("left").run(), active: (e) => e.isActive({ textAlign: "left" }) },
    { label: "Align center", shortcut: `${mod}Shift+E`, icon: AlignCenter, run: (e) => e.chain().focus().setTextAlign("center").run(), active: (e) => e.isActive({ textAlign: "center" }) },
    { label: "Align right", shortcut: `${mod}Shift+R`, icon: AlignRight, run: (e) => e.chain().focus().setTextAlign("right").run(), active: (e) => e.isActive({ textAlign: "right" }) },
    { label: "Justify", shortcut: `${mod}Shift+J`, icon: AlignJustify, run: (e) => e.chain().focus().setTextAlign("justify").run(), active: (e) => e.isActive({ textAlign: "justify" }) },
  ],
  [
    { label: "Highlight", shortcut: `${mod}Shift+H`, icon: Highlighter, run: (e) => e.chain().focus().toggleHighlight().run(), active: (e) => e.isActive("highlight") },
    { label: "Checklist", shortcut: `${mod}Shift+9`, icon: ListChecks, run: (e) => e.chain().focus().toggleTaskList().run(), active: (e) => e.isActive("taskList") },
    { label: "Quote", shortcut: `${mod}Shift+B`, icon: Quote, run: (e) => e.chain().focus().toggleBlockquote().run(), active: (e) => e.isActive("blockquote") },
    { label: "Code block", shortcut: `${mod}Alt+C`, icon: Code2, run: (e) => e.chain().focus().toggleCodeBlock().run(), active: (e) => e.isActive("codeBlock") },
    { label: "Divider", icon: Minus, run: (e) => e.chain().focus().setHorizontalRule().run() },
  ],
];

const sel = "h-8 shrink-0 rounded-md border border-line bg-paper px-1.5 text-sm text-ink hover:bg-hover";
const sep = <span aria-hidden="true" className="mx-1.5 h-5 w-px shrink-0 bg-line" />;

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
      {sep}
      <select
        aria-label="Font" title="Font" className={sel}
        value={FONT_FAMILIES.find((f) => f.value === editor.getAttributes("textStyle").fontFamily)?.value ?? ""}
        onChange={(ev) => { const v = ev.target.value; (v ? editor.chain().focus().setFontFamily(v) : editor.chain().focus().unsetFontFamily()).run(); }}
      >
        <option value="">Font</option>
        {FONT_FAMILIES.map((f) => <option key={f.label} value={f.value}>{f.label}</option>)}
      </select>
      <select
        aria-label="Size" title="Size" className={sel}
        value={FONT_SIZES.find((n) => `${n}px` === editor.getAttributes("textStyle").fontSize)?.toString() ?? ""}
        onChange={(ev) => { const v = ev.target.value; (v ? editor.chain().focus().setFontSize(`${v}px`) : editor.chain().focus().unsetFontSize()).run(); }}
      >
        <option value="">Size</option>
        {FONT_SIZES.map((n) => <option key={n} value={n}>{n}</option>)}
      </select>
      {sep}
      <LinkButton editor={editor} />
      <TableMenu editor={editor} />
    </div>
  );
}
