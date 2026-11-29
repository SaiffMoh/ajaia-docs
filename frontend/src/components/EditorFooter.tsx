import type { Editor } from "@tiptap/react";
import { useEditorState } from "@tiptap/react";

export default function EditorFooter({ editor }: { editor: Editor | null }) {
  const counts = useEditorState({
    editor,
    selector: (s) => {
      const c = s.editor?.storage.characterCount;
      return { words: (c?.words() as number) ?? 0, chars: (c?.characters() as number) ?? 0 };
    },
  });
  if (!counts) return null;
  const n = (v: number, one: string) => `${v.toLocaleString()} ${one}${v === 1 ? "" : "s"}`;
  return (
    <p className="mx-auto mt-3 max-w-[816px] px-2 text-right text-xs text-muted">
      {n(counts.words, "word")} · {n(counts.chars, "character")}
    </p>
  );
}
