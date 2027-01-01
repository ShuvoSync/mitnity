"use client";
import Link from "next/link";
import { useState } from "react";
import { useApi } from "@/lib/api";
import type { MyOrder, OrderStatus, Page } from "@/lib/types";
import { EventTicket } from "@/parts/EventTicket";
import { Empty, Label, LoadState } from "@/parts/Messages";

const LABELS: Partial<Record<OrderStatus, string>> = { paying: "Not paid yet", waiting: "Waiting list" };

export function MyTickets() {
  const [page, setPage] = useState(1);
  const { data, error, reload } = useApi<Page<MyOrder>>(`my/orders?page=${page}`);
  if (!data) return <LoadState error={error} reload={reload} />;
  if (data.count === 0) {
    return (
      <Empty title="No tickets yet" text="Tickets you book with the email of this account show up here.">
        <Link className="m-btn" href="/">Find an event</Link>
      </Empty>
    );
  }
  const over = (order: MyOrder) => order.event.status === "cancelled" || Date.parse(order.event.ends_at) < Date.now();
  const coming = data.results.filter((order) => !over(order)).reverse(); // the API sends the latest first
  const past = data.results.filter(over);
  const list = (orders: MyOrder[]) => (
    <div className="m-tickets">
      {orders.map((order) => {
        const number = order.ticket_count;
        return (
          <EventTicket
            key={order.code} event={order.event} href={`/orders/${order.code}`} off={over(order)}
            stubText={number === 1 ? "1 ticket" : `${number} tickets`}
            label={order.event.status === "cancelled" ? <Label kind="bad">Cancelled</Label>
              : LABELS[order.status] && <Label kind="warn">{LABELS[order.status]}</Label>}
          />
        );
      })}
    </div>
  );
  return (
    <>
      {coming.length > 0 && list(coming)}
      {past.length > 0 && <section className="m-section"><h2 className="m-heading">Past</h2>{list(past)}</section>}
      <div className="m-row">
        {page > 1 && <button className="m-btn m-btn--soft" type="button" onClick={() => setPage(page - 1)}>Newer</button>}
        {data.next && <button className="m-btn m-btn--soft" type="button" onClick={() => setPage(page + 1)}>Older</button>}
      </div>
    </>
  );
}
