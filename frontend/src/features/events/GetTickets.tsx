"use client";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { api, useAction, useApi } from "@/lib/api";
import { shortTime } from "@/lib/dates";
import { money, price } from "@/lib/money";
import type { EventDetail, PublicTicketType, User } from "@/lib/types";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { TicketCount } from "@/parts/TicketCount";

const MAX = 10; // the same as MAX_TICKETS in backend/events/orders.py

type Props = { event: EventDetail; open: boolean; loggedIn: boolean };

/** Choose tickets, then name and email. The tickets come after the link in the email. */
export function GetTickets({ event, open, loggedIn }: Props) {
  const router = useRouter();
  const onSale = event.ticket_types.filter((kind) => kind.on_sale);
  const available = onSale.filter((kind) => !kind.sold_out);
  const full = onSale.length > 0 && available.length === 0;
  const [waiting, setWaiting] = useState(full); // joining the waiting list instead
  const choices = waiting ? onSale.filter((kind) => full || kind.sold_out) : available;
  const [counts, setCounts] = useState<Record<string, number>>(choices.length === 1 ? { [choices[0]!.id]: 1 } : {});
  const [sentTo, setSentTo] = useState("");
  const { busy, error, fields, run, clear } = useAction();
  const me = useApi<User>(loggedIn && open ? "user-details" : null).data;

  const chosen = choices.filter((kind) => counts[kind.id]);
  const number = chosen.reduce((sum, kind) => sum + counts[kind.id]!, 0);
  const total = chosen.reduce((sum, kind) => sum + counts[kind.id]! * Number(kind.price), 0);

  if (!open || onSale.length === 0) {
    const later = event.ticket_types.find((kind) => kind.sales_start && Date.parse(kind.sales_start) > Date.now());
    return (
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">Tickets</h2>
        <p className="m-dim">
          {event.status === "cancelled" ? "This event was cancelled. Everyone with a ticket got an email."
            : !open ? "This event has ended."
            : later ? `Tickets are on sale from ${shortTime(later.sales_start!, event.timezone)}.`
            : "No tickets are on sale right now."}
        </p>
      </section>
    );
  }

  if (sentTo) {
    return (
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">Check your email</h2>
        <Note kind="ok">We sent a link to {sentTo}.</Note>
        <p className="m-dim">
          Open it {waiting ? "to join the waiting list" : total ? "to pay and get your tickets" : "to get your tickets"}. Your place is only
          kept after that. The link works for 24 hours.
        </p>
        <button className="m-btn m-btn--soft" type="button" onClick={() => setSentTo("")}>Change something</button>
      </section>
    );
  }

  function order(asWaiting: boolean, form: FormData) {
    const email = String(form.get("email")).trim();
    return run(async () => {
      await api(`e/${event.slug}/${asWaiting ? "waitlist" : "join"}`, {
        method: "POST",
        body: {
          name: form.get("name"),
          email,
          items: chosen.map((kind) => ({ ticket_type: kind.id, quantity: counts[kind.id] })),
        },
      });
      setWaiting(asWaiting);
      setSentTo(email);
    });
  }
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const pressed = (event.nativeEvent as SubmitEvent).submitter as HTMLButtonElement | null;
    void order(waiting || pressed?.value === "waitlist", new FormData(event.currentTarget));
  }
  function switchTo(list: boolean) {
    setWaiting(list);
    setCounts({});
    clear();
  }

  return (
    <section className="m-card m-card--stack">
      <h2 className="m-card-title">{waiting ? "Waiting list" : "Tickets"}</h2>
      {waiting && <p className="m-dim">{full ? "This event is full." : "These tickets are sold out."} We email you if places become free.</p>}
      <div className="m-rows">
        {(waiting ? choices : onSale).map((kind) => (
          <Row key={kind.id} kind={kind} currency={event.currency} soldOut={!waiting && kind.sold_out}>
            <TicketCount
              name={kind.name}
              value={counts[kind.id] ?? 0}
              max={MAX - number + (counts[kind.id] ?? 0)}
              onChange={(value) => setCounts({ ...counts, [kind.id]: value })}
            />
          </Row>
        ))}
      </div>
      {!full && onSale.length > available.length && (
        <button className="m-btn m-btn--text" type="button" onClick={() => switchTo(!waiting)}>
          {waiting ? "Back to tickets" : "Waiting list for sold out tickets"}
        </button>
      )}
      <form key={me?.id ?? "guest"} className="m-stack" onSubmit={submit}>
        <Field label="Name" name="name" autoComplete="name" required maxLength={100} defaultValue={me?.full_name ?? ""} error={fields.name} />
        <Field label="Email" name="email" type="email" autoComplete="email" required defaultValue={me?.email ?? ""}
          help="We send your tickets to this address." error={fields.email} />
        {error && <Note kind="bad">{fields.items ?? error.message}</Note>}
        {error?.code === "event_full" && !waiting && (
          <button className="m-btn m-btn--soft m-btn--wide" value="waitlist" disabled={busy}>Join the waiting list</button>
        )}
        {error?.code === "event_not_full" && (
          <button className="m-btn m-btn--soft m-btn--wide" type="button" onClick={() => { switchTo(false); router.refresh(); }}>Show free places</button>
        )}
        <button className="m-btn m-btn--wide" disabled={busy || number === 0}>
          {number === 0 ? "Choose your tickets" : waiting ? "Join the waiting list" : total ? `Get tickets for ${money(total, event.currency)}` : "Get tickets"}
        </button>
      </form>
    </section>
  );
}

function Row({ kind, currency, soldOut, children }: { kind: PublicTicketType; currency: string; soldOut: boolean; children: React.ReactNode }) {
  return (
    <div>
      <div className="m-rows__text">
        <strong className="m-strong">{kind.name}</strong>
        {kind.description && <div className="m-small m-dim">{kind.description}</div>}
        <div className="m-price">{price(kind.price, currency)}</div>
      </div>
      {soldOut ? <span className="m-label m-warn">Sold out</span> : children}
    </div>
  );
}
