export function relativeTime(iso: string): string {
  // Backend may return naive UTC timestamps; treat missing zone as UTC.
  const d = new Date(/[zZ]|[+-]\d\d:?\d\d$/.test(iso) ? iso : iso + "Z");
  const s = Math.round((Date.now() - d.getTime()) / 1000);
  if (s < 45) return "just now";
  const m = Math.round(s / 60);
  if (m < 60) return `${m} min ago`;
  const h = Math.round(m / 60);
  if (h < 24) return `${h} hr ago`;
  const days = Math.round(h / 24);
  if (days < 7) return `${days} day${days === 1 ? "" : "s"} ago`;
  return d.toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" });
}

export function download(filename: string, content: string, type: string) {
  const url = URL.createObjectURL(new Blob([content], { type }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  document.body.appendChild(a);
  a.click();
  a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}

export function safeFilename(title: string) {
  return (title.trim().replace(/[\\/:*?"<>|]+/g, "-") || "document").slice(0, 80);
}

/** Tiny HTML -> Markdown converter covering the sanitizer allowlist. */
export function htmlToMarkdown(html: string): string {
  const root = new DOMParser().parseFromString(html, "text/html").body;
  const inline = (n: Node): string => {
    if (n.nodeType === Node.TEXT_NODE) return (n.textContent ?? "").replace(/([*_`\\])/g, "\\$1");
    if (!(n instanceof HTMLElement)) return "";
    const inner = () => Array.from(n.childNodes).map(inline).join("");
    switch (n.tagName.toLowerCase()) {
      case "strong": case "b": return `**${inner()}**`;
      case "em": case "i": return `*${inner()}*`;
      case "u": return `<u>${inner()}</u>`;
      case "s": return `~~${inner()}~~`;
      case "code": return `\`${n.textContent ?? ""}\``;
      case "br": return "  \n";
      case "a": return `[${inner()}](${n.getAttribute("href") ?? ""})`;
      default: return inner();
    }
  };
  const block = (n: Element, indent = ""): string => {
    const tag = n.tagName.toLowerCase();
    const text = () => Array.from(n.childNodes).map(inline).join("");
    switch (tag) {
      case "h1": return `# ${text()}\n\n`;
      case "h2": return `## ${text()}\n\n`;
      case "h3": return `### ${text()}\n\n`;
      case "p": return `${text()}\n\n`;
      case "hr": return `---\n\n`;
      case "pre": return "```\n" + (n.textContent ?? "") + "\n```\n\n";
      case "blockquote":
        return Array.from(n.children).map((c) => block(c)).join("").trimEnd().split("\n")
          .map((l) => `> ${l}`.trimEnd()).join("\n") + "\n\n";
      case "table": {
        const rows = Array.from(n.querySelectorAll("tr")).map((tr) =>
          Array.from(tr.children).map((c) => Array.from(c.childNodes).map(inline).join("").replace(/\s*\n\s*/g, " ").replace(/\|/g, "\\|").trim()));
        if (!rows.length) return "";
        const w = Math.max(...rows.map((r) => r.length));
        const fmt = (r: string[]) => `| ${Array.from({ length: w }, (_, i) => r[i] ?? "").join(" | ")} |`;
        return [fmt(rows[0]), `| ${Array(w).fill("---").join(" | ")} |`, ...rows.slice(1).map(fmt)].join("\n") + "\n\n";
      }
      case "ul": case "ol": {
        let i = 0;
        const items = Array.from(n.children).filter((c) => c.tagName.toLowerCase() === "li").map((li) => {
          i++;
          const isTask = li.hasAttribute("data-checked");
          const marker = (tag === "ul" ? "-" : `${i}.`) + (isTask ? (li.getAttribute("data-checked") === "true" ? " [x]" : " [ ]") : "");
          const parts: string[] = [];
          const nested: string[] = [];
          Array.from(li.childNodes).forEach((c) => {
            const t = c instanceof HTMLElement ? c.tagName.toLowerCase() : "";
            if (t === "ul" || t === "ol") nested.push(block(c as Element, indent + "  ").trimEnd());
            else if (t === "label") { /* task checkbox */ }
            else if (t === "p" || t === "div") parts.push(Array.from(c.childNodes).map(inline).join(""));
            else parts.push(inline(c));
          });
          return `${indent}${marker} ${parts.join(" ").trim()}` + (nested.length ? "\n" + nested.join("\n") : "");
        });
        return items.join("\n") + (indent ? "\n" : "\n\n");
      }
      default: return text() ? `${text()}\n\n` : "";
    }
  };
  return Array.from(root.children).map((c) => block(c)).join("").replace(/\n{3,}/g, "\n\n").trim() + "\n";
}
