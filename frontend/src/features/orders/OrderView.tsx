"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, useAction, useApi } from "@/lib/api";
import { clock } from "@/lib/dates";
import { webLink } from "@/lib/links";
import { money } from "@/lib/money";
import type { Order, OrderStatus } from "@/lib/types";
import { Ask } from "@/parts/Dialog";
import { Empty, LoadState, Note } from "@/parts/Messages";
import { EventFacts } from "./EventFacts";
import { OrderTickets } from "./OrderTickets";

const TITLES: Record<OrderStatus, string> = {
  new: "Almost done",
  paying: "Waiting for payment",
  waiting: "You are on the waiting list",
  confirmed: "You are going",
  cancelled: "This order is cancelled",
};

export function OrderView({ code }: { code: string }) {
  const path = `orders/${encodeURIComponent(code)}`;
  const order = useApi<Order>(path);
  const confirm = useAction();
  const cancel = useAction();
  const [asking, setAsking] = useState(false);
  const { data, reload, setData } = order;

  // The payment company tells the API, not this page. So look again for two minutes.
  const paying = data?.status === "paying";
  useEffect(() => {
    if (!paying) return;
    let left = 24;
    const timer = setInterval(() => (left-- > 0 ? reload() : clearInterval(timer)), 5000);
    return () => clearInterval(timer);
  }, [paying, reload]);

  if (order.status === 404) {
    return (
      <Empty title="This link does not work" text="It is not valid or has expired. Please order again.">
        <Link className="m-btn" href="/">Find an event</Link>
      </Empty>
    );
  }
  if (!data) return <LoadState error={order.error} reload={reload} />;

  const { event, status } = data;
  const costs = Number(data.total) > 0;
  const mayCancel = status !== "cancelled" && event.status === "published" && Date.parse(event.ends_at) > Date.now();
  const press = (waitlist: boolean) =>
    confirm.run(async () => {
      const result = await api<Order>(`${path}/confirm`, { method: "POST", body: { waitlist } });
      const payPage = webLink(result.checkout_url);
      if (payPage) window.location.assign(payPage);
      else setData(result);
    });

  return (
    <>
      <div>
        <p className="m-dim">{TITLES[status]}</p>
        <h1 className="m-title">{event.title}</h1>
      </div>
      {event.status === "cancelled" && <Note kind="bad">The organizer cancelled this event. If you paid, your money is on its way back.</Note>}
      <section className="m-card m-card--stack">
        <EventFacts event={event} />
        <div className="m-rows">
          {data.items.map((item) => (
            <div key={item.ticket_type}>
              <div className="m-rows__text"><strong className="m-strong">{item.quantity} x {item.ticket_type}</strong></div>
              <span className="m-price">{costs ? money(Number(item.unit_price) * item.quantity, event.currency) : "Free"}</span>
            </div>
          ))}
          {costs && data.items.length > 1 && (
            <div><div className="m-rows__text">Total</div><span className="m-price">{money(data.total, event.currency)}</span></div>
          )}
        </div>

        {confirm.error && <Note kind="bad">{confirm.error.message}</Note>}
        {status === "new" && event.status === "published" && (
          confirm.error?.code === "event_full"
            ? <button className="m-btn m-btn--wide" type="button" disabled={confirm.busy} onClick={() => press(true)}>Join the waiting list</button>
            : <>
                <p className="m-dim">Press the button to {costs ? "pay and " : ""}get your tickets. Until then no place is kept for you.</p>
                <button className="m-btn m-btn--wide" type="button" disabled={confirm.busy} onClick={() => press(false)}>
                  {costs ? `Pay ${money(data.total, event.currency)}` : "Get my tickets"}
                </button>
              </>
        )}
        {paying && (
          <>
            <Note kind="warn">
              {data.reserved_until && `Your places are kept until ${clock(data.reserved_until, event.timezone)}. `}
              If you just paid, your tickets appear here in a moment.
            </Note>
            <button className="m-btn m-btn--wide" type="button" disabled={confirm.busy} onClick={() => press(false)}>Pay {money(data.total, event.currency)}</button>
          </>
        )}
        {status === "waiting" && <Note>We email you if places become free. You do not have to do anything.</Note>}
        {status === "confirmed" && <Note kind="ok">Show these codes at the door. They are in your email too.</Note>}
        {status === "cancelled" && event.status === "published" && <Link className="m-btn" href={`/e/${event.slug}`}>See the event</Link>}
      </section>

      {status === "confirmed" && <OrderTickets order={data} onChange={reload} />}

      {mayCancel && (
        <div className="m-row">
          <button className="m-btn m-btn--text" type="button" onClick={() => setAsking(true)}>
            {status === "waiting" ? "Leave the waiting list" : "I cannot come"}
          </button>
        </div>
      )}
      <Ask
        title={status === "waiting" ? "Leave the waiting list?" : "Cancel everything in this order?"}
        text={costs && status === "confirmed"
          ? "You get your money back in full if the event has not started. You cannot undo this."
          : "Someone else can have your place. You cannot undo this."}
        open={asking} onClose={() => setAsking(false)} keep="Keep it" action={status === "waiting" ? "Leave" : "Cancel order"}
        busy={cancel.busy} error={cancel.error?.message}
        onYes={() => cancel.run(async () => {
          await api(`${path}/cancel`, { method: "POST" });
          setAsking(false);
          reload();
        })}
      />
    </>
  );
}
