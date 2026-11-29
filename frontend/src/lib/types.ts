export type Role = "owner" | "editor" | "viewer";
export type ShareRole = "viewer" | "editor";

export interface User { id: number; email: string; name: string }
export type AccessVia = "owner" | "share" | "project";
export interface ProjectRef { id: number; name: string }
export interface DocSummary {
  id: number; title: string; updated_at: string; owner: User; my_role: Role;
  access_via?: AccessVia; project?: ProjectRef | null;
}
export interface Document {
  id: number; title: string; content_html: string; version: number;
  created_at: string; updated_at: string; owner: User; my_role: Role;
  access_via?: AccessVia; project?: ProjectRef | null;
}
export interface Share { user: User; role: ShareRole; created_at: string }
export interface DocList { owned: DocSummary[]; shared: DocSummary[] }
export interface LoginResponse { access_token: string; token_type: "bearer"; user: User }

export type PresenceState = "viewing" | "editing";
export interface PresenceOther { user: User; state: PresenceState; last_seen: string }
export interface PresenceInfo { others: PresenceOther[]; version: number; updated_at: string; updated_by: User | null }
export interface VersionSummary { id: number; version: number; title: string; created_at: string; created_by: User | null }
export interface VersionDetail extends VersionSummary { content_html: string }

export type AiAction = "summarize" | "improve" | "continue" | "shorter";
export interface AiStatus { available: boolean; providers: string[]; reason: string | null }
export interface AiAssistRequest { document_id: number; action: AiAction; text: string }
export interface AiAssistResponse { html: string; provider: string; model: string }

export interface ProjectSummary { id: number; name: string; owner: User; my_role: Role; document_count: number; updated_at: string }
export interface ProjectMember { user: User; role: ShareRole; created_at?: string }
export interface ProjectDetail { id: number; name: string; owner: User; my_role: Role; members: ProjectMember[]; documents: DocSummary[] }
