import type { ProjectDetail, ProjectMember, ProjectSummary, AiAssistRequest, AiAssistResponse, AiStatus, PresenceInfo, PresenceState, VersionDetail, VersionSummary, DocList, Document, LoginResponse, Share, ShareRole, User } from "./types";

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

async function request<T>(method: string, path: string, body?: unknown, isForm = false, signal?: AbortSignal): Promise<T> {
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
    res = await fetch(`/api${path}`, { method, headers, body: payload, signal });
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
  aiStatus: () => request<AiStatus>("GET", "/ai/status"),
  aiAssist: (body: AiAssistRequest, signal?: AbortSignal) => request<AiAssistResponse>("POST", "/ai/assist", body, false, signal),
  authConfig: () => request<{ signup_enabled: boolean }>("GET", "/auth/config"),
  register: (body: { name: string; email: string; password: string; invite_code: string }) =>
    request<LoginResponse>("POST", "/auth/register", body),
  login: (email: string, password: string) => request<LoginResponse>("POST", "/auth/login", { email, password }),
  me: () => request<User>("GET", "/auth/me"),
  users: () => request<User[]>("GET", "/users"),
  listDocs: () => request<DocList>("GET", "/documents"),
  createDoc: (title?: string, projectId?: number) =>
    request<Document>("POST", "/documents", { ...(title ? { title } : {}), ...(projectId ? { project_id: projectId } : {}) }),
  getDoc: (id: number) => request<Document>("GET", `/documents/${id}`),
  patchDoc: (id: number, body: { version: number; title?: string; content_html?: string }) =>
    request<Document>("PATCH", `/documents/${id}`, body),
  deleteDoc: (id: number) => request<void>("DELETE", `/documents/${id}`),
  importDoc: (file: File, projectId?: number) => {
    const fd = new FormData();
    fd.append("file", file);
    if (projectId) fd.append("project_id", String(projectId));
    return request<Document>("POST", "/documents/import", fd, true);
  },
  listShares: (id: number) => request<Share[]>("GET", `/documents/${id}/shares`),
  addShare: (id: number, email: string, role: ShareRole) => request<Share>("POST", `/documents/${id}/shares`, { email, role }),
  listProjects: () => request<ProjectSummary[]>("GET", "/projects"),
  createProject: (name: string) => request<ProjectSummary>("POST", "/projects", { name }),
  getProject: (id: number) => request<ProjectDetail>("GET", `/projects/${id}`),
  renameProject: (id: number, name: string) => request<ProjectSummary>("PATCH", `/projects/${id}`, { name }),
  deleteProject: (id: number) => request<void>("DELETE", `/projects/${id}`),
  addProjectMember: (id: number, email: string, role: ShareRole) => request<ProjectMember>("POST", `/projects/${id}/members`, { email, role }),
  removeProjectMember: (id: number, userId: number) => request<void>("DELETE", `/projects/${id}/members/${userId}`),
  moveDoc: (id: number, projectId: number | null) => request<Document>("PUT", `/documents/${id}/project`, { project_id: projectId }),
  removeShare: (id: number, userId: number) => request<void>("DELETE", `/documents/${id}/shares/${userId}`),
  heartbeat: (id: number, state: PresenceState) => request<PresenceInfo>("POST", `/documents/${id}/presence`, { state }),
  leavePresence: (id: number) => request<void>("DELETE", `/documents/${id}/presence`),
  listVersions: (id: number) => request<VersionSummary[]>("GET", `/documents/${id}/versions`),
  getVersion: (id: number, vid: number) => request<VersionDetail>("GET", `/documents/${id}/versions/${vid}`),
  restoreVersion: (id: number, vid: number, version: number) =>
    request<Document>("POST", `/documents/${id}/versions/${vid}/restore`, { version }),
};

export function friendlyError(e: unknown): string {
  if (!(e instanceof ApiError)) return "Something went wrong. Please try again.";
  switch (e.code) {
    case "UNSUPPORTED_FILE_TYPE": return "That file type isn't supported. Use .txt, .md or .docx.";
    case "FILE_TOO_LARGE": return "That file is larger than 4 MB.";
    case "EMPTY_FILE": return "That file is empty.";
    case "IMPORT_FAILED": return "We couldn't read that file. It may be corrupted.";
    case "USER_NOT_FOUND": return "No user with that email address.";
    case "CANNOT_SHARE_WITH_SELF": return "You already own this document.";
    case "FORBIDDEN": return "You don't have permission to do that.";
    case "PROJECT_NOT_FOUND": return "Project not found.";
    case "DOCUMENT_NOT_FOUND": return "Document not found.";
    case "INVALID_CREDENTIALS": return "Incorrect email or password.";
    case "CONTENT_TOO_LARGE": return "This document is too large to save.";
    case "INVALID_INVITE_CODE": return "That invite code isn't valid.";
    case "SIGNUP_DISABLED": return "Sign-up is currently closed.";
    case "WEAK_PASSWORD": return "Password needs at least 10 characters, with a letter and a number.";
    case "EMAIL_TAKEN": return "An account with that email already exists.";
    case "VALIDATION_ERROR": return "Please check the fields and try again.";
    case "RATE_LIMITED": {
      const s = Number(e.details.retry_after_seconds);
      return Number.isFinite(s) && s > 0 ? `Too many attempts. Try again in ${s} second${s === 1 ? "" : "s"}.` : "Too many attempts. Please wait a moment and try again.";
    }
    default:
      if (e.status === 415) return "That file type isn't supported. Use .txt, .md or .docx.";
      if (e.status === 413) return "That file is larger than 4 MB.";
      return e.message || "Something went wrong.";
  }
}
