"use client";
import { useRouter } from "next/navigation";
import { CATEGORIES } from "@/lib/categories";

/** Every filter is in the address, so a search can be shared and the back button works. */
export function Filters({ query }: { query: Record<string, string> }) {
  const router = useRouter();
  function set(name: string, value: string) {
    const next = new URLSearchParams(query);
    next.delete("page");
    if (value) next.set(name, value);
    else next.delete(name);
    router.push(`/search?${next}`);
  }
  const toggle = (name: string, value: string, words: string) => (
    <button
      className="m-btn m-btn--soft"
      type="button"
      aria-pressed={query[name] === value}
      onClick={() => set(name, query[name] === value ? "" : value)}
    >
      {words}
    </button>
  );
  return (
    <div className="m-row">
      <select className="m-input m-input--short" aria-label="Event type" value={query.category ?? ""} onChange={(e) => set("category", e.target.value)}>
        <option value="">All types</option>
        {Object.entries(CATEGORIES).map(([value, { name }]) => <option key={value} value={value}>{name}</option>)}
      </select>
      {toggle("free", "true", "Free")}
      {toggle("format", "online", "Online")}
      {toggle("format", "in_person", "In person")}
    </div>
  );
}
