"use client";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import type { Sent } from "@/lib/types";
import { Dialog } from "@/parts/Dialog";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { CodeForm } from "./CodeForm";

type Props = { kind: "email" | "phone"; current: string | null; onSaved: () => void };

/** The change only happens after the code that we send to the new address. */
export function ChangeContact({ kind, current, onSaved }: Props) {
  const [open, setOpen] = useState(false);
  const [sent, setSent] = useState<{ id: string; to: string } | null>(null);
  const { busy, error, fields, run, clear } = useAction();
  const field = `new_${kind}`;
  function close() {
    setOpen(false);
    setSent(null);
    clear();
  }
  return (
    <div>
      <div className="m-rows__text">
        <strong className="m-strong">{kind === "email" ? "Email" : "Phone"}</strong>
        <div className="m-small m-dim">{current ?? "Not added yet"}</div>
      </div>
      <button className="m-btn m-btn--soft" type="button" onClick={() => setOpen(true)}>{current ? "Change" : "Add"}</button>
      <Dialog title={sent ? "Enter your code" : kind === "email" ? "New email" : "New phone"} open={open} onClose={close}>
        {sent ? (
          <CodeForm path={`auth/${kind}/change/verify`} id={sent.id} sentTo={sent.to} button="Confirm" onDone={() => { close(); onSaved(); }} />
        ) : (
          <form
            className="m-stack"
            onSubmit={(event) => {
              event.preventDefault();
              const to = String(new FormData(event.currentTarget).get(field)).trim();
              void run(async () => {
                const answer = await api<Sent>(`auth/${kind}/change`, { method: "POST", body: { [field]: to } });
                setSent({ id: answer.verification_id, to });
              });
            }}
          >
            {kind === "email"
              ? <Field label="New email" name={field} type="email" autoComplete="email" required autoFocus help="We send a code to this address." error={fields[field]} />
              : <Field label="New phone" name={field} type="tel" autoComplete="tel" required autoFocus help="With the country code, such as +971. We send a code by SMS." error={fields[field]} />}
            {error && !fields[field] && <Note kind="bad">{error.message}</Note>}
            <div className="m-row">
              <button className="m-btn m-btn--soft" type="button" onClick={close}>Close</button>
              <button className="m-btn" disabled={busy}>Send code</button>
            </div>
          </form>
        )}
      </Dialog>
    </div>
  );
}
