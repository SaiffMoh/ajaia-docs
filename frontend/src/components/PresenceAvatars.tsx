import type { PresenceOther } from "../lib/types";
import Avatar from "./Avatar";

export default function PresenceAvatars({ others }: { others: PresenceOther[] }) {
  if (others.length === 0) return null;
  const shown = others.slice(0, 3);
  const extra = others.length - shown.length;
  const label = (o: PresenceOther) => `${o.user.name} is ${o.state === "editing" ? "editing" : "viewing"}`;
  return (
    <ul aria-label="People in this document" className="flex items-center -space-x-1.5">
      {shown.map((o) => (
        <li key={o.user.id} title={label(o)} aria-label={label(o)} className="relative rounded-full ring-2 ring-paper">
          <Avatar name={o.user.name} size={26} />
          {o.state === "editing" && <span aria-hidden="true" className="absolute -bottom-0.5 -right-0.5 h-2 w-2 rounded-full bg-accent ring-2 ring-paper" />}
        </li>
      ))}
      {extra > 0 && (
        <li
          title={others.slice(3).map(label).join(", ")}
          aria-label={`${extra} more people`}
          className="grid h-[26px] min-w-[26px] place-items-center rounded-full bg-hover px-1 text-xs font-medium text-muted ring-2 ring-paper"
        >
          +{extra}
        </li>
      )}
    </ul>
  );
}
