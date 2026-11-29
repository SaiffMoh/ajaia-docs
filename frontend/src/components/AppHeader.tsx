import { useNavigate } from "react-router-dom";
import { useAuth } from "../lib/auth";
import Avatar from "./Avatar";
import ThemeToggle from "./ThemeToggle";

export default function AppHeader() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  return (
    <header className="border-b border-line bg-paper">
      <div className="mx-auto flex h-14 max-w-4xl items-center justify-between px-4">
        <div className="flex items-center gap-2 font-semibold tracking-tight">
          <span className="grid h-7 w-7 place-items-center rounded-md bg-accent font-serif text-sm text-accent-ink" aria-hidden="true">A</span>
          Ajaia Docs
        </div>
        <div className="flex items-center gap-2 text-sm">
          <ThemeToggle />
          {user && <Avatar name={user.name} />}
          <span className="hidden text-muted sm:inline">{user?.name}</span>
          <button
            onClick={() => { logout(); nav("/login"); }}
            className="ml-1 rounded-md border border-line px-3 py-1.5 hover:bg-hover"
          >
            Sign out
          </button>
        </div>
      </div>
    </header>
  );
}
