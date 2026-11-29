import type { Role } from "../lib/types";

const styles: Record<Role, string> = {
  owner: "bg-hover text-muted",
  editor: "bg-accent-soft text-accent-text",
  viewer: "bg-warning-soft text-warning-text",
};
const labels: Record<Role, string> = { owner: "Owner", editor: "Editor", viewer: "Viewer" };

export default function RoleBadge({ role }: { role: Role }) {
  return (
    <span className={`inline-block rounded-full px-2 py-0.5 text-xs font-medium ${styles[role]}`}>{labels[role]}</span>
  );
}
