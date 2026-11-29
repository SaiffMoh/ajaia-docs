export type Role = "owner" | "editor" | "viewer";
export type ShareRole = "viewer" | "editor";

export interface User { id: number; email: string; name: string }
export interface DocSummary { id: number; title: string; updated_at: string; owner: User; my_role: Role }
export interface Document {
  id: number; title: string; content_html: string; version: number;
  created_at: string; updated_at: string; owner: User; my_role: Role;
}
export interface Share { user: User; role: ShareRole; created_at: string }
export interface DocList { owned: DocSummary[]; shared: DocSummary[] }
export interface LoginResponse { access_token: string; token_type: "bearer"; user: User }
