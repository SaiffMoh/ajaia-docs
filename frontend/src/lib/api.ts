import type { DocList, Document, LoginResponse, Share, ShareRole, User } from "./types";

const TOKEN_KEY = "ajaia.token";
const USER_KEY = "ajaia.user";

export const session = {
  get token(): string | null {
    try { return localStorage.getItem(TOKEN_KEY); } catch { return null; }
  },
  get user(): User | null {
    try { const v = localStorage.getItem(USER_KEY); return v ? (JSON.parse(v) as User) : null; } catch { return null; }
  },
  set(token: string, user: User) {
    try { localStorage.setItem(TOKEN_KEY, token); localStorage.setItem(USER_KEY, JSON.stringify(user)); } catch { /* ignore */ }
  },
  clear() {
    try { localStorage.removeItem(TOKEN_KEY); localStorage.removeItem(USER_KEY); } catch { /* ignore */ }
  },
};

export class ApiError extends Error {
  status: number;
  code: string;
  details: Record<string, unknown>;
  constructor(status: number, code: string, message: string, details: Record<string, unknown> = {}) {
    super(message);
    this.status = status;
    this.code = code;
    this.details = details;
  }
  get isNetwork() { return this.status === 0; }
}

async function request<T>(method: string, path: string, body?: unknown, isForm = false): Promise<T> {
  const headers: Record<string, string> = {};
  const token = session.token;
  if (token) headers.Authorization = `Bearer ${token}`;
  let payload: BodyInit | undefined;
  if (body !== undefined) {
    if (isForm) payload = body as FormData;
    else { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  }
  let res: Response;
  try {
    res = await fetch(`/api${path}`, { method, headers, body: payload });
  } catch {
    throw new ApiError(0, "NETWORK_ERROR", "Can't reach the server. Check your connection.");
  }
  if (res.status === 204) return undefined as T;
  let data: unknown = null;
  try { data = await res.json(); } catch { /* non-JSON */ }
  if (!res.ok) {
    const env = (data as { error?: { code?: string; message?: string; details?: Record<string, unknown> } } | null)?.error;
    const err = new ApiError(res.status, env?.code ?? "UNKNOWN", env?.message ?? `Request failed (${res.status})`, env?.details ?? {});
    if (res.status === 401 && path !== "/auth/login") {
      session.clear();
      if (location.pathname !== "/login") location.assign("/login");
    }
    throw err;
  }
  return data as T;
}

export const api = {
  login: (email: string, password: string) => request<LoginResponse>("POST", "/auth/login", { email, password }),
  me: () => request<User>("GET", "/auth/me"),
  users: () => request<User[]>("GET", "/users"),
  listDocs: () => request<DocList>("GET", "/documents"),
  createDoc: (title?: string) => request<Document>("POST", "/documents", title ? { title } : {}),
  getDoc: (id: number) => request<Document>("GET", `/documents/${id}`),
  patchDoc: (id: number, body: { version: number; title?: string; content_html?: string }) =>
    request<Document>("PATCH", `/documents/${id}`, body),
  deleteDoc: (id: number) => request<void>("DELETE", `/documents/${id}`),
  importDoc: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<Document>("POST", "/documents/import", fd, true);
  },
  listShares: (id: number) => request<Share[]>("GET", `/documents/${id}/shares`),
  addShare: (id: number, email: string, role: ShareRole) => request<Share>("POST", `/documents/${id}/shares`, { email, role }),
  removeShare: (id: number, userId: number) => request<void>("DELETE", `/documents/${id}/shares/${userId}`),
};

export function friendlyError(e: unknown): string {
  if (!(e instanceof ApiError)) return "Something went wrong. Please try again.";
  switch (e.code) {
    case "UNSUPPORTED_FILE_TYPE": return "That file type isn't supported. Use .txt, .md or .docx.";
    case "FILE_TOO_LARGE": return "That file is larger than 5 MB.";
    case "EMPTY_FILE": return "That file is empty.";
    case "IMPORT_FAILED": return "We couldn't read that file. It may be corrupted.";
    case "USER_NOT_FOUND": return "No user with that email address.";
    case "CANNOT_SHARE_WITH_SELF": return "You already own this document.";
    case "FORBIDDEN": return "You don't have permission to do that.";
    case "DOCUMENT_NOT_FOUND": return "Document not found.";
    case "INVALID_CREDENTIALS": return "Incorrect email or password.";
    case "CONTENT_TOO_LARGE": return "This document is too large to save.";
    default:
      if (e.status === 415) return "That file type isn't supported. Use .txt, .md or .docx.";
      if (e.status === 413) return "That file is larger than 5 MB.";
      return e.message || "Something went wrong.";
  }
}
