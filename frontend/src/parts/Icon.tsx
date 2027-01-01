import { icons } from "@generated/icons";

export type IconName = keyof typeof icons;

/** A line icon from design/icons. Always next to words, or in a button with a name. */
export function Icon({ name, className = "" }: { name: IconName; className?: string }) {
  return (
    <svg className={`m-icon ${className}`} viewBox="0 0 24 24" aria-hidden="true">
      <path d={icons[name]} />
    </svg>
  );
}
