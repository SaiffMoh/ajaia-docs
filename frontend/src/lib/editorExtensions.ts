import StarterKit from "@tiptap/starter-kit";
import Placeholder from "@tiptap/extension-placeholder";
import Highlight from "@tiptap/extension-highlight";
import TextAlign from "@tiptap/extension-text-align";
import { TextStyleKit } from "@tiptap/extension-text-style";
import { TableKit } from "@tiptap/extension-table";
import { TaskItem, TaskList } from "@tiptap/extension-list";
import { CharacterCount } from "@tiptap/extensions";

// Fixed lists: the toolbar only ever offers these values.
export const FONT_FAMILIES = [
  { label: "Serif", value: "'Source Serif 4', Charter, Georgia, serif" },
  { label: "Sans", value: "'Inter', system-ui, sans-serif" },
  { label: "Mono", value: "'JetBrains Mono', ui-monospace, Menlo, Consolas, monospace" },
  { label: "Hand", value: "'Caveat', 'Comic Sans MS', cursive" },
] as const;

export const FONT_SIZES = [12, 14, 16, 18, 20, 24, 28, 32, 36] as const;

export const editorExtensions = [
  StarterKit.configure({
    link: { openOnClick: false, autolink: true, defaultProtocol: "https", protocols: ["http", "https", "mailto"] },
  }),
  Placeholder.configure({ placeholder: "Start writing…" }),
  TextStyleKit.configure({ color: false, backgroundColor: false, lineHeight: false }),
  TextAlign.configure({ types: ["heading", "paragraph"] }),
  Highlight,
  TaskList,
  TaskItem.configure({ nested: true }),
  TableKit.configure({ table: { resizable: false } }),
  CharacterCount,
];
