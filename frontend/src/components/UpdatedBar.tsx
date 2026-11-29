export default function UpdatedBar({ name, busy, onLoad }: { name: string | null; busy: boolean; onLoad: () => void }) {
  return (
    <div role="status" className="banner-in border-b border-line bg-accent-soft">
      <div className="mx-auto flex max-w-[816px] flex-wrap items-center gap-3 px-4 py-2 text-sm text-accent-text">
        <span className="flex-1 basis-60">{name ?? "Someone"} updated this document</span>
        <button onClick={onLoad} disabled={busy} className="rounded-md border border-accent-text/40 bg-paper px-3 py-1 font-medium hover:bg-hover disabled:opacity-60">
          {busy ? "Loading…" : "Load changes"}
        </button>
      </div>
    </div>
  );
}
