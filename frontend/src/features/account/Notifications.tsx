"use client";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import type { Preferences } from "@/lib/types";
import { Note } from "@/parts/Messages";

// Push comes with the Android app.
const SWITCHES: [channel: "email" | "sms", name: string, words: string][] = [
  ["email", "event_updates", "Email: news about my events"],
  ["email", "promotions", "Email: offers and tips"],
  ["email", "security", "Email: security of my account"],
  ["sms", "event_reminders", "SMS: reminders before an event"],
  ["sms", "urgent", "SMS: urgent changes"],
];

/** Each switch saves by itself. */
export function Notifications({ saved }: { saved: Preferences }) {
  const [now, setNow] = useState(saved);
  const { busy, error, run } = useAction();
  return (
    <section className="m-card m-card--stack">
      <h2 className="m-card-title">Messages from us</h2>
      {error && <Note kind="bad">{error.message}</Note>}
      <div>
        {SWITCHES.map(([channel, name, words]) => (
          <label className="m-check" key={channel + name}>
            <input
              type="checkbox" checked={now[channel]?.[name] ?? false} disabled={busy}
              onChange={(event) => {
                const notification_prefs = { [channel]: { [name]: event.target.checked } };
                void run(async () => {
                  setNow((await api<{ notification_prefs: Preferences }>("profile", { method: "PATCH", body: { notification_prefs } })).notification_prefs);
                });
              }}
            />
            {words}
          </label>
        ))}
      </div>
    </section>
  );
}
