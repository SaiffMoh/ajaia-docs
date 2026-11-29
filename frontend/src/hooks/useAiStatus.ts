import { useEffect, useState } from "react";
import { api } from "../lib/api";
import type { AiStatus } from "../lib/types";

// Fetched once per session; shared by every consumer.
let cached: AiStatus | null = null;
let inflight: Promise<AiStatus> | null = null;

function load(): Promise<AiStatus> {
  if (cached) return Promise.resolve(cached);
  inflight ??= api
    .aiStatus()
    .then((s) => (cached = s))
    .catch(() => (cached = { available: false, providers: [], reason: "Couldn't check AI status" }))
    .finally(() => { inflight = null; });
  return inflight;
}

/** `null` while loading. */
export function useAiStatus(): AiStatus | null {
  const [status, setStatus] = useState<AiStatus | null>(cached);
  useEffect(() => {
    let alive = true;
    void load().then((s) => { if (alive) setStatus(s); });
    return () => { alive = false; };
  }, []);
  return status;
}
