import { useState } from "react";
import { Moon, Sun } from "lucide-react";

function current(): "light" | "dark" {
  const t = document.documentElement.dataset.theme;
  if (t === "dark" || t === "light") return t;
  return window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
}

export default function ThemeToggle({ menu = false }: { menu?: boolean }) {
  const [theme, setTheme] = useState<"light" | "dark">(current);
  function toggle() {
    const next = theme === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    try { localStorage.setItem("ajaia.theme", next); } catch { /* ignore */ }
    setTheme(next);
  }
  const Icon = theme === "dark" ? Sun : Moon;
  return (
    <button
      type="button"
      role={menu ? "menuitem" : undefined}
      onClick={toggle}
      aria-label="Toggle theme"
      title={theme === "dark" ? "Switch to light theme" : "Switch to dark theme"}
      className={menu
        ? "flex w-full items-center gap-2 px-3 py-2 text-left text-sm hover:bg-hover"
        : "grid h-8 w-8 place-items-center rounded-md text-muted hover:bg-hover hover:text-ink"}
    >
      <Icon size={16} aria-hidden="true" className={menu ? "text-muted" : undefined} />
      {menu && <span aria-hidden="true">{theme === "dark" ? "Light theme" : "Dark theme"}</span>}
    </button>
  );
}
