"use client";
import { useState } from "react";
import { api, useAction, useApi } from "@/lib/api";
import { fromLocalInput, shortTime, toLocalInput } from "@/lib/dates";
import { price } from "@/lib/money";
import type { MyEvent, TicketType } from "@/lib/types";
import { Dialog } from "@/parts/Dialog";
import { Field } from "@/parts/Field";
import { Icon } from "@/parts/Icon";
import { Label, LoadState, Note } from "@/parts/Messages";
import { useMyEvent } from "./EventFrame";

/** For example Regular, VIP or Early bird. */
export function TicketTypes() {
  const { event } = useMyEvent();
  const path = `events/${event.id}/ticket-types`;
  const { data, error, reload } = useApi<TicketType[]>(path);
  const [editing, setEditing] = useState<TicketType | "new" | null>(null);
  if (!data) return <LoadState error={error} reload={reload} />;
  const locked = event.status === "cancelled";
  return (
    <section className="m-card">
      <div className="m-row">
        <h2 className="m-card-title">Ticket types</h2>
        {!locked && <button className="m-btn m-push" type="button" onClick={() => setEditing("new")}><Icon name="plus" />Add type</button>}
      </div>
      <div className="m-rows">
        {data.map((kind) => (
          <div key={kind.id}>
            <div className="m-rows__text">
              <strong className="m-strong">{kind.name}</strong>
              <div className="m-small m-dim">{[kind.places === null ? "No limit" : `${kind.places} places`, saleText(kind, event)].filter(Boolean).join(", ")}</div>
              <span className="m-price">{price(kind.price, event.currency)}</span>
            </div>
            {!kind.on_sale && <Label kind="warn">Not on sale</Label>}
            {!locked && <button className="m-round" type="button" aria-label={`Change ${kind.name}`} onClick={() => setEditing(kind)}><Icon name="edit" /></button>}
          </div>
        ))}
      </div>
      {data.length === 0 && <p className="m-dim">Add at least one type before you publish.</p>}
      <Dialog title={editing === "new" ? "New ticket type" : "Change ticket type"} open={editing !== null} onClose={() => setEditing(null)}>
        {editing && (
          <TypeForm path={path} event={event} kind={editing === "new" ? null : editing} onClose={() => setEditing(null)} onSaved={() => { setEditing(null); reload(); }} />
        )}
      </Dialog>
    </section>
  );
}

function saleText({ sales_start: from, sales_end: until }: TicketType, { timezone }: MyEvent) {
  return [from && `from ${shortTime(from, timezone)}`, until && `until ${shortTime(until, timezone)}`].filter(Boolean).join(" ");
}

type FormProps = { path: string; event: MyEvent; kind: TicketType | null; onClose: () => void; onSaved: () => void };

function TypeForm({ path, event, kind, onClose, onSaved }: FormProps) {
  const { busy, error, fields, run } = useAction();
  const local = (time: string | null | undefined) => (time ? toLocalInput(time, event.timezone) : "");
  return (
    <form
      className="m-stack"
      onSubmit={(submitted) => {
        submitted.preventDefault();
        const form = new FormData(submitted.currentTarget);
        const text = (name: string) => String(form.get(name) ?? "").trim();
        const time = (name: string) => (text(name) ? fromLocalInput(text(name), event.timezone) : null);
        const body = {
          name: text("name"), description: text("description"), price: text("price") || "0",
          places: text("places") ? Number(text("places")) : null,
          sales_start: time("sales_start"), sales_end: time("sales_end"),
        };
        void run(async () => {
          await api(kind ? `${path}/${kind.id}` : path, { method: kind ? "PATCH" : "POST", body });
          onSaved();
        });
      }}
    >
      <Field label="Name" name="name" required maxLength={60} placeholder="VIP" defaultValue={kind?.name} error={fields.name} />
      <Field label="What is included" name="description" maxLength={300} defaultValue={kind?.description} error={fields.description} />
      <Field label={event.currency ? `Price in ${event.currency}` : "Price"} name="price" type="number" min={0} max={999999} step="0.01"
        defaultValue={kind ? Number(kind.price) : 0} error={fields.price}
        help={event.currency ? "0 means free. People who already ordered keep their price." : "0 means free. For a price, first choose a currency under Edit."} />
      <Field label="Places" name="places" type="number" min={0} max={100000} defaultValue={kind?.places ?? ""} help="Leave it empty for no limit." error={fields.places} />
      <Field label="Sale starts" name="sales_start" type="datetime-local" defaultValue={local(kind?.sales_start)} help="Empty: now." error={fields.sales_start} />
      <Field label="Sale ends" name="sales_end" type="datetime-local" defaultValue={local(kind?.sales_end)} help="Empty: when the event ends." error={fields.sales_end} />
      {error && <Note kind="bad">{error.message}</Note>}
      <div className="m-row">
        {kind && (
          <button className="m-btn m-btn--bad" type="button" disabled={busy}
            onClick={() => run(async () => { await api(`${path}/${kind.id}`, { method: "DELETE" }); onSaved(); })}>
            Delete
          </button>
        )}
        <button className="m-btn m-btn--soft" type="button" onClick={onClose}>Close</button>
        <button className="m-btn" disabled={busy}>Save</button>
      </div>
    </form>
  );
}
