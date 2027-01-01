"use client";
import { useState } from "react";
import { useApi } from "@/lib/api";
import { shortTime } from "@/lib/dates";
import { price } from "@/lib/money";
import type { OrderStatus, OrganizerOrder, Page } from "@/lib/types";
import { Label, LoadState } from "@/parts/Messages";
import { useMyEvent } from "./EventFrame";

const STATES: [OrderStatus | "", string][] = [["", "All"], ["confirmed", "Confirmed"], ["paying", "Paying"], ["waiting", "Waiting"], ["cancelled", "Cancelled"]];
const KIND = { confirmed: "ok", paying: "warn", waiting: "warn", cancelled: "bad", new: undefined } as const;

/** Who ordered, who still has to pay and who is waiting. */
export function Orders() {
  const { event } = useMyEvent();
  const [state, setState] = useState<OrderStatus | "">("");
  const [page, setPage] = useState(1);
  const { data, error, reload } = useApi<Page<OrganizerOrder>>(`events/${event.id}/orders?page=${page}${state ? `&status=${state}` : ""}`);
  return (
    <>
      <div className="m-row">
        {STATES.map(([value, name]) => (
          <button key={name} className="m-btn m-btn--soft" type="button" aria-pressed={state === value} onClick={() => { setState(value); setPage(1); }}>{name}</button>
        ))}
      </div>
      {!data && <LoadState error={error} reload={reload} />}
      {data && (
        <section className="m-card">
          <h2 className="m-card-title">{data.count === 1 ? "1 order" : `${data.count} orders`}</h2>
          {data.count === 0 && <p className="m-dim">Nobody here yet.</p>}
          <div className="m-rows">
            {data.results.map((order) => (
              <div key={order.id}>
                <div className="m-rows__text">
                  <strong className="m-strong">{order.name}</strong>
                  <div className="m-small m-dim m-break">{order.email}</div>
                  <div className="m-small m-dim">{order.items.map((item) => `${item.quantity} x ${item.ticket_type}`).join(", ")}, {shortTime(order.created_at, event.timezone)}</div>
                </div>
                <span className="m-price">{price(order.total, event.currency)}</span>
                <Label kind={KIND[order.status]}>{STATES.find(([value]) => value === order.status)?.[1] ?? order.status}</Label>
              </div>
            ))}
          </div>
          <Pages page={page} next={data.next} onChange={setPage} />
        </section>
      )}
    </>
  );
}

export function Pages({ page, next, onChange }: { page: number; next: string | null; onChange: (page: number) => void }) {
  if (page === 1 && !next) return null;
  return (
    <div className="m-row">
      <button className="m-btn m-btn--soft" type="button" disabled={page === 1} onClick={() => onChange(page - 1)}>Back</button>
      <button className="m-btn m-btn--soft" type="button" disabled={!next} onClick={() => onChange(page + 1)}>Next</button>
    </div>
  );
}
