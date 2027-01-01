"use client";
import Link from "next/link";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import type { Order } from "@/lib/types";
import { Ask } from "@/parts/Dialog";
import { Label } from "@/parts/Messages";
import { QrCode } from "@/parts/QrCode";

/** One card with a QR code for each person. */
export function OrderTickets({ order, onChange }: { order: Order; onChange: () => void }) {
  const [asking, setAsking] = useState<string | null>(null);
  const { busy, error, run, clear } = useAction();
  const mayCancel = order.event.status === "published" && Date.parse(order.event.ends_at) > Date.now();
  return (
    <>
      {order.tickets.map((ticket, i) => (
        <section key={ticket.ticket_code} className="m-card m-card--stack">
          <div className="m-row">
            <h2 className="m-card-title">{ticket.ticket_type}</h2>
            <span className="m-push">
              {ticket.status === "cancelled" ? <Label kind="bad">Cancelled</Label>
                : ticket.checked_in_at ? <Label kind="ok">Checked in</Label>
                : <span className="m-dim">Ticket {i + 1} of {order.tickets.length}</span>}
            </span>
          </div>
          {ticket.status === "joined" && (
            <>
              <QrCode text={ticket.ticket_code} label={`QR code of ticket ${i + 1}`} />
              <div className="m-row">
                <Link className="m-btn m-btn--soft" href={`/tickets/${ticket.ticket_code}`}>
                  {order.event.format === "online" ? "How to join online" : "Open this ticket"}
                </Link>
                {mayCancel && !ticket.checked_in_at && order.tickets.length > 1 && (
                  <button className="m-btn m-btn--text" type="button" onClick={() => { clear(); setAsking(ticket.ticket_code); }}>Cancel this ticket</button>
                )}
              </div>
            </>
          )}
        </section>
      ))}
      <Ask
        title="Cancel this ticket?" text="The other tickets stay valid. If you paid for it, the money comes back. You cannot undo this."
        open={asking !== null} onClose={() => setAsking(null)} keep="Keep it" action="Cancel ticket" busy={busy} error={error?.message}
        onYes={() => run(async () => {
          await api(`tickets/${asking}/cancel`, { method: "POST" });
          setAsking(null);
          onChange();
        })}
      />
    </>
  );
}
