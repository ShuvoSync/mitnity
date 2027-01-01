"use client";
import { useState } from "react";
import { Icon } from "./Icon";

export type Theme = "dark" | "light";

/** Remembers the choice in a cookie, so the server already sends the right theme. */
export function ThemeButton({ theme }: { theme: Theme }) {
  const [current, setCurrent] = useState(theme);
  function change() {
    const next: Theme = current === "dark" ? "light" : "dark";
    document.documentElement.dataset.theme = next;
    document.cookie = `mitnity-theme=${next}; path=/; max-age=31536000; samesite=lax`;
    setCurrent(next);
  }
  return (
    <button className="m-round" type="button" onClick={change} aria-label={`Use the ${current === "dark" ? "light" : "dark"} theme`}>
      <Icon name="sun" className="m-sun" />
      <Icon name="moon" className="m-moon" />
    </button>
  );
}
