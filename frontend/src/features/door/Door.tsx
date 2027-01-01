"use client";
import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import { api, goToLogin, useApi } from "@/lib/api";
import { ApiError, messageOf } from "@/lib/errors";
import type { Guest, Page } from "@/lib/types";
import { Empty, LoadState, Note } from "@/parts/Messages";
import { GuestList } from "./GuestList";
import { Scanner } from "./Scanner";

type Result = { kind: "ok" | "warn" | "bad"; title: string; text: string };

/** For the organizer and the helpers: scan a ticket, or find the guest by name. */
export function Door({ eventId }: { eventId: string }) {
  const inside = useApi<Page<Guest>>(`events/${encodeURIComponent(eventId)}/guests?status=joined&checked_in=true`);
  const [result, setResult] = useState<Result | null>(null);
  const [round, setRound] = useState(0); // the guest list loads again after each scan
  const last = useRef({ code: "", time: 0 });
  const { reload } = inside;

  const scanned = useCallback(async (code: string) => {
    // The camera sees the same ticket many times while someone holds it up.
    if (code === last.current.code && Date.now() - last.current.time < 5000) return;
    last.current = { code, time: Date.now() };
    try {
      const guest = await api<Guest>(`events/${eventId}/check-in`, { method: "POST", body: { ticket_code: code } });
      setResult({ kind: "ok", title: guest.name, text: `${guest.ticket_type}. Welcome!` });
      navigator.vibrate?.(100);
      reload();
      setRound((n) => n + 1);
    } catch (error) {
      if (error instanceof ApiError && error.status === 401) return goToLogin();
      const used = error instanceof ApiError && error.code === "already_checked_in";
      const wrong = error instanceof ApiError && (error.code === "invalid_ticket" || error.status === 400);
      setResult({
        kind: used ? "warn" : "bad",
        title: used ? "Already used" : wrong ? "Not valid" : "Not checked in",
        text: used ? "Someone already came in with this ticket." : wrong ? "This is not a ticket for this event." : messageOf(error),
      });
      navigator.vibrate?.([100, 80, 100]);
      if (!used && !wrong) last.current.code = ""; // no connection: let the same ticket try again
    } finally {
      last.current.time = Date.now();
    }
  }, [eventId, reload]);

  if (inside.status === 404) {
    return <Empty title="Event not found" text="Ask the organizer to add you as a helper."><Link className="m-btn" href="/organizer">My events</Link></Empty>;
  }
  if (!inside.data) return <LoadState error={inside.error} reload={reload} />;
  return (
    <>
      <div>
        <h1 className="m-title">Check in</h1>
        <p className="m-dim">{inside.data.count} inside</p>
      </div>
      <div aria-live="assertive">
        {result && <Note kind={result.kind}><strong className="m-card-big">{result.title}</strong><br />{result.text}</Note>}
      </div>
      <Scanner onCode={scanned} />
      <GuestList key={round} eventId={eventId} canCheckIn onCheckIn={reload} />
    </>
  );
}
