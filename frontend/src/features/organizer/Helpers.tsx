"use client";
import { useRef } from "react";
import { api, useAction, useApi } from "@/lib/api";
import type { Helper } from "@/lib/types";
import { Field } from "@/parts/Field";
import { Icon } from "@/parts/Icon";
import { LoadState, Note } from "@/parts/Messages";
import { useMyEvent } from "./EventFrame";

/** People who may check guests in. They cannot change the event. */
export function Helpers() {
  const { event } = useMyEvent();
  const path = `events/${event.id}/helpers`;
  const { data, error, reload } = useApi<Helper[]>(path);
  const add = useAction();
  const remove = useAction();
  const form = useRef<HTMLFormElement>(null);
  if (!data) return <LoadState error={error} reload={reload} />;
  return (
    <section className="m-card m-card--stack">
      <h2 className="m-card-title">Helpers</h2>
      <p className="m-dim">A helper sees the guest list and can check guests in, nothing else. They need a Mitnity account with this email. We do not email them, so tell them yourself.</p>
      <form ref={form} className="m-stack" onSubmit={(submitted) => {
        submitted.preventDefault();
        const email = new FormData(submitted.currentTarget).get("email");
        void add.run(async () => {
          await api(path, { method: "POST", body: { email } });
          form.current?.reset();
          reload();
        });
      }}>
        <Field label="Email of the helper" name="email" type="email" required error={add.fields.email ?? add.error?.message} />
        <div className="m-row"><button className="m-btn" disabled={add.busy}>Add helper</button></div>
      </form>
      {remove.error && <Note kind="bad">{remove.error.message}</Note>}
      <div className="m-rows">
        {data.map((helper) => (
          <div key={helper.id}>
            <div className="m-rows__text m-break">{helper.email}</div>
            <button className="m-round" type="button" disabled={remove.busy} aria-label={`Remove ${helper.email}`}
              onClick={() => remove.run(async () => { await api(`${path}/${helper.id}`, { method: "DELETE" }); reload(); })}>
              <Icon name="close" />
            </button>
          </div>
        ))}
      </div>
    </section>
  );
}
