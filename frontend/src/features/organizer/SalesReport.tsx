"use client";
import { useApi } from "@/lib/api";
import { money, price } from "@/lib/money";
import type { Sales } from "@/lib/types";
import { LoadState, Note } from "@/parts/Messages";
import { useMyEvent } from "./EventFrame";

export function SalesReport() {
  const { event } = useMyEvent();
  const { data, error, status, reload } = useApi<Sales>(`events/${event.id}/sales`);
  // The address does not exist while FEATURE_PAYMENTS is off.
  if (status === 404) return <Note>Paid tickets are not switched on yet, so there are no sales. Free tickets are under Guests.</Note>;
  if (!data) return <LoadState error={error} reload={reload} />;
  const numbers: [string, string][] = [["Received", data.received_amount], ["Refunded", data.refunded_amount], ["Left", data.net_amount]];
  return (
    <>
      <div className="m-grid m-grid--numbers">
        {numbers.map(([name, amount]) => (
          <section className="m-card" key={name}><span className="m-dim">{name}</span><div className="m-number">{money(amount, data.currency)}</div></section>
        ))}
      </div>
      <section className="m-card">
        <h2 className="m-card-title">Valid tickets</h2>
        {data.tickets.length === 0 && <p className="m-dim">No tickets yet.</p>}
        <div className="m-rows">
          {data.tickets.map((row) => (
            <div key={row.name + row.price}>
              <div className="m-rows__text"><strong className="m-strong">{row.name}</strong><div className="m-price">{price(row.price, data.currency)}</div></div>
              <span>{row.valid}</span>
            </div>
          ))}
        </div>
      </section>
      <p className="m-small m-dim">Fees of the payment company are not included.</p>
    </>
  );
}
