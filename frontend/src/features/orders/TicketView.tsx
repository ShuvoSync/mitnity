"use client";
import Link from "next/link";
import { useApi } from "@/lib/api";
import { webLink } from "@/lib/links";
import type { Ticket } from "@/lib/types";
import { Empty, Label, LoadState, Note } from "@/parts/Messages";
import { QrCode } from "@/parts/QrCode";
import { EventFacts } from "./EventFacts";

/** One ticket: for the person at the door, or to send to a friend. */
export function TicketView({ code }: { code: string }) {
  const { data, error, status, reload } = useApi<Ticket>(`tickets/${encodeURIComponent(code)}`);
  if (status === 404) {
    return <Empty title="This ticket does not exist" text="Check the link in your email."><Link className="m-btn" href="/">Find an event</Link></Empty>;
  }
  if (!data) return <LoadState error={error} reload={reload} />;
  const online = webLink(data.online_url);
  return (
    <>
      <h1 className="m-title">{data.event.title}</h1>
      {data.event.status === "cancelled" && <Note kind="bad">The organizer cancelled this event.</Note>}
      <section className="m-card m-card--stack">
        <div className="m-row">
          <div className="m-rows__text"><strong className="m-strong">{data.name}</strong><div className="m-dim">{data.ticket_type}</div></div>
          {data.status === "cancelled" ? <Label kind="bad">Cancelled</Label> : data.checked_in_at && <Label kind="ok">Checked in</Label>}
        </div>
        {data.status === "joined" && <QrCode text={code} label="QR code of your ticket" />}
        <EventFacts event={data.event} />
        {online && <a className="m-btn m-btn--wide" href={online} target="_blank" rel="noreferrer">Join online</a>}
      </section>
      <div className="m-row"><Link className="m-btn m-btn--text" href={`/e/${data.event.slug}`}>See the event</Link></div>
    </>
  );
}
