import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "../lib/api";
import type { PresenceOther, User } from "../lib/types";

const HEARTBEAT_MS = 5000;
const TYPING_WINDOW_MS = 10000;

export interface Remote { version: number; updatedBy: User | null }

/** Heartbeats presence while the tab is visible. All failures are ignored. */
export function usePresence(docId: number, isDirty: boolean, localVersion: number) {
  const [others, setOthers] = useState<PresenceOther[]>([]);
  const [remote, setRemote] = useState<Remote | null>(null);
  const lastTyped = useRef(0);
  const dirtyRef = useRef(isDirty);
  const versionRef = useRef(localVersion);

  useEffect(() => {
    dirtyRef.current = isDirty;
    if (isDirty) lastTyped.current = Date.now();
  }, [isDirty]);
  useEffect(() => {
    versionRef.current = localVersion;
    setRemote((r) => (r && r.version <= localVersion ? null : r));
  }, [localVersion]);

  useEffect(() => {
    let alive = true;
    const beat = async () => {
      if (document.visibilityState !== "visible") return;
      const editing = dirtyRef.current || Date.now() - lastTyped.current < TYPING_WINDOW_MS;
      try {
        const r = await api.heartbeat(docId, editing ? "editing" : "viewing");
        if (!alive) return;
        setOthers(r.others);
        setRemote(r.version > versionRef.current ? { version: r.version, updatedBy: r.updated_by } : null);
      } catch { /* presence is best effort */ }
    };
    const leave = () => { api.leavePresence(docId).catch(() => {}); };
    void beat();
    const id = window.setInterval(() => void beat(), HEARTBEAT_MS);
    const onVis = () => { if (document.visibilityState === "visible") void beat(); };
    document.addEventListener("visibilitychange", onVis);
    window.addEventListener("pagehide", leave);
    return () => {
      alive = false;
      window.clearInterval(id);
      document.removeEventListener("visibilitychange", onVis);
      window.removeEventListener("pagehide", leave);
      leave();
    };
  }, [docId]);

  const clearRemote = useCallback(() => setRemote(null), []);
  return { others, remote, clearRemote };
}
