export type SaveState = "saved" | "dirty" | "saving" | "error" | "conflict";

export default function SaveStatus({ state, onRetry }: { state: SaveState; onRetry: () => void }) {
  let content: React.ReactNode;
  switch (state) {
    case "saving": content = <span className="text-muted">Saving…</span>; break;
    case "dirty": content = <span className="text-muted">Unsaved changes</span>; break;
    case "error":
      content = (
        <span className="text-danger-text">
          Offline / error –{" "}
          <button onClick={onRetry} className="underline hover:no-underline">retry</button>
        </span>
      );
      break;
    case "conflict": content = <span className="text-warning-text">Not saved – conflict</span>; break;
    default: content = <span className="text-muted">Saved</span>;
  }
  return <div role="status" aria-live="polite" className="save-status text-sm">{content}</div>;
}
