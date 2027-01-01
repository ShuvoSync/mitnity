"use client";
import Link from "next/link";
import { useState } from "react";
import { useApi } from "@/lib/api";
import type { HelpedEvent, MyEvent, Page, PublicEvent, Quota } from "@/lib/types";
import { EventTicket } from "@/parts/EventTicket";
import { Icon } from "@/parts/Icon";
import { Empty, Label, LoadState } from "@/parts/Messages";

export const hasEnded = (event: PublicEvent) => Date.parse(event.ends_at) < Date.now();

export function StatusLabel({ event }: { event: PublicEvent }) {
  if (event.status === "cancelled") return <Label kind="bad">Cancelled</Label>;
  if (event.status === "draft") return <Label kind="warn">Draft</Label>;
  return hasEnded(event) ? <Label>Ended</Label> : <Label kind="ok">Published</Label>;
}

export function MyEvents() {
  const [page, setPage] = useState(1);
  const mine = useApi<Page<MyEvent>>(`events?page=${page}`);
  const helping = useApi<Page<HelpedEvent>>("events/helping");
  const quota = useApi<Quota>("event-quota");
  const help = helping.data?.results.filter((event) => event.status === "published" && !hasEnded(event)) ?? [];
  return (
    <>
      <div className="m-row">
        <div>
          <h1 className="m-title">My events</h1>
          {quota.data && <p className="m-dim">You can have {quota.data.standard_event_limit} active events at the same time.</p>}
        </div>
        <Link className="m-btn m-push" href="/organizer/new"><Icon name="plus" />Create event</Link>
      </div>
      {!mine.data && <LoadState error={mine.error} reload={mine.reload} />}
      {mine.data?.count === 0 && (
        <Empty picture="mic" title="No events yet" text="Make your first one. It stays a draft until you publish it.">
          <Link className="m-btn" href="/organizer/new">Create event</Link>
        </Empty>
      )}
      {mine.data && mine.data.count > 0 && (
        <div className="m-tickets">
          {mine.data.results.map((event) => (
            <EventTicket
              key={event.id} event={event} href={`/organizer/${event.id}`} label={<StatusLabel event={event} />}
              off={event.status === "cancelled" || hasEnded(event)}
            />
          ))}
        </div>
      )}
      <div className="m-row">
        {page > 1 && <button className="m-btn m-btn--soft" type="button" onClick={() => setPage(page - 1)}>Newer</button>}
        {mine.data?.next && <button className="m-btn m-btn--soft" type="button" onClick={() => setPage(page + 1)}>Older</button>}
      </div>
      {help.length > 0 && (
        <section className="m-section">
          <h2 className="m-heading">You help at the door</h2>
          <div className="m-tickets">{help.map((event) => <EventTicket key={event.id} event={event} href={`/door/${event.id}`} stubText="Check in" />)}</div>
        </section>
      )}
    </>
  );
}
