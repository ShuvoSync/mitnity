"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { api, useAction, useApi } from "@/lib/api";
import type { Guest, MyEvent, OrganizerOrder, Page } from "@/lib/types";
import { CopyLink } from "@/parts/CopyLink";
import { Ask } from "@/parts/Dialog";
import { Icon } from "@/parts/Icon";
import { Note } from "@/parts/Messages";
import { EventFacts } from "../orders/EventFacts";
import { useMyEvent } from "./EventFrame";
import { hasEnded } from "./MyEvents";

/** Numbers first, then what you can do now. */
export function Overview() {
  const { event, setEvent } = useMyEvent();
  const router = useRouter();
  const path = `events/${event.id}`;
  const live = event.status !== "draft";
  const guests = useApi<Page<Guest>>(live ? `${path}/guests?status=joined` : null);
  const inside = useApi<Page<Guest>>(live ? `${path}/guests?status=joined&checked_in=true` : null);
  const waiting = useApi<Page<OrganizerOrder>>(live ? `${path}/orders?status=waiting` : null);
  const publish = useAction();
  const end = useAction();
  const [asking, setAsking] = useState(false);

  const draft = event.status === "draft";
  const open = event.status === "published" && !hasEnded(event);
  const joined = guests.data?.count;
  const percent = joined !== undefined && event.capacity ? Math.min(100, Math.round((joined / event.capacity) * 100)) : null;

  return (
    <>
      {draft && (
        <section className="m-card m-card--stack">
          <h2 className="m-card-title">Ready to publish?</h2>
          <p className="m-dim">
            Only you can see this draft. After publishing, {event.visibility === "public"
              ? "everyone can find it in the search." : "only people with the link can see it. You can change that under Edit."}
          </p>
          {publish.error && <Note kind="bad">{publish.error.message}</Note>}
          <div className="m-row">
            <button className="m-btn" type="button" disabled={publish.busy}
              onClick={() => publish.run(async () => setEvent(await api<MyEvent>(`${path}/publish`, { method: "POST" })))}>
              Publish event
            </button>
            <Link className="m-btn m-btn--soft" href={`/organizer/${event.id}/tickets`}><Icon name="ticket" />Ticket types</Link>
          </div>
        </section>
      )}
      {live && (
        <div className="m-grid m-grid--numbers">
          <Number name="Tickets" value={joined} of={event.capacity} percent={percent} />
          <Number name="Checked in" value={inside.data?.count} of={joined} />
          <Number name="Orders waiting" value={waiting.data?.count} />
        </div>
      )}
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">When and where</h2>
        <EventFacts event={event} />
        {live && (
          <div className="m-row">
            <Link className="m-btn m-btn--soft" href={`/e/${event.slug}`}>See the event page</Link>
            <CopyLink path={`/e/${event.slug}`} />
          </div>
        )}
      </section>
      {(draft || open) && (
        <div className="m-row">
          <button className="m-btn m-btn--text" type="button" onClick={() => setAsking(true)}>{draft ? "Delete this draft" : "Cancel this event"}</button>
        </div>
      )}
      <Ask
        title={draft ? "Delete this draft?" : "Cancel this event?"}
        text={draft ? "You cannot undo this."
          : `${joined ? `All guests (${joined} tickets)` : "All guests"} get an email, and paid tickets are refunded. You cannot undo this.`}
        open={asking} onClose={() => setAsking(false)} keep={draft ? "Keep draft" : "Keep event"} action={draft ? "Delete draft" : "Cancel event"}
        busy={end.busy} error={end.error?.message}
        onYes={() => end.run(async () => {
          if (draft) {
            await api(path, { method: "DELETE" });
            router.push("/organizer");
          } else {
            setEvent(await api<MyEvent>(`${path}/cancel`, { method: "POST" }));
            setAsking(false);
          }
        })}
      />
    </>
  );
}

function Number({ name, value, of, percent }: { name: string; value?: number; of?: number | null; percent?: number | null }) {
  return (
    <section className="m-card m-card--stack">
      <div>
        <span className="m-dim">{name}</span>
        <div className="m-number">{value ?? "…"}{of ? ` of ${of}` : ""}</div>
      </div>
      {percent != null && <div className="m-progress" role="img" aria-label={`${percent} percent`}><i style={{ width: `${percent}%` }} /></div>}
    </section>
  );
}
