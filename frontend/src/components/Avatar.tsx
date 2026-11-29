export default function Avatar({ name, size = 28 }: { name: string; size?: number }) {
  return (
    <span
      aria-hidden="true"
      style={{ width: size, height: size, fontSize: size * 0.43 }}
      className="inline-grid shrink-0 place-items-center rounded-full bg-accent-soft font-semibold text-accent-text"
    >
      {(name.trim()[0] ?? "?").toUpperCase()}
    </span>
  );
}
