"use client";
import { useState } from "react";
import { Icon } from "./Icon";

export function CopyLink({ path }: { path: string }) {
  const [state, setState] = useState<"" | "copied" | "failed">("");
  async function copy() {
    try {
      await navigator.clipboard.writeText(window.location.origin + path);
      setState("copied");
    } catch {
      setState("failed"); // browsers allow this only on HTTPS and localhost
    }
    setTimeout(() => setState(""), 3000);
  }
  return (
    <button className="m-btn m-btn--soft" type="button" onClick={copy}>
      <Icon name={state === "copied" ? "check" : "link"} />
      <span role="status">{state === "copied" ? "Copied" : state === "failed" ? "Copy it from the address bar" : "Copy link"}</span>
    </button>
  );
}
