"use client";
import { useEffect, useState } from "react";
import { api, useAction } from "@/lib/api";
import type { Sent } from "@/lib/types";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";

type Props = {
  /** The address that checks the code, for example "auth/account-verify". */
  path: string;
  id: string;
  sentTo: string;
  button: string;
  onDone: (answer: { reset_token?: string }) => void | Promise<void>;
};

const WAIT = 60; // seconds between two codes, see VERIFICATION_SETTINGS in the API

/** The six numbers from the email or SMS. Every flow with a code uses this. */
export function CodeForm({ path, id, sentTo, button, onDone }: Props) {
  const check = useAction();
  const again = useAction();
  const [wait, setWait] = useState(WAIT);
  const [sentAgain, setSentAgain] = useState(false);

  useEffect(() => {
    if (wait <= 0) return;
    const timer = setTimeout(() => setWait(wait - 1), 1000);
    return () => clearTimeout(timer);
  }, [wait]);

  return (
    <form
      className="m-stack"
      onSubmit={(event) => {
        event.preventDefault();
        const code = String(new FormData(event.currentTarget).get("code")).replace(/\D/g, "");
        void check.run(async () => {
          await onDone(await api(path, { method: "POST", body: { verification_id: id, code } }));
        });
      }}
    >
      <p className="m-dim">We sent a code to {sentTo}. It works for 10 minutes.</p>
      <Field
        label="Code" name="code" className="m-code" inputMode="numeric" autoComplete="one-time-code" required autoFocus
        pattern="\s*(\d\s*){6}" title="6 numbers" maxLength={12} error={check.fields.code ?? check.error?.message}
      />
      {again.error && <Note kind="bad">{again.error.message}</Note>}
      {sentAgain && !again.error && <Note kind="ok">A new code is on its way. The old one no longer works.</Note>}
      <button className="m-btn m-btn--wide" disabled={check.busy}>{button}</button>
      <button
        className="m-btn m-btn--text" type="button" disabled={wait > 0 || again.busy}
        onClick={() => again.run(async () => {
          setSentAgain(false);
          await api<Sent>(`${path}/resend`, { method: "POST", body: { verification_id: id } });
          check.clear();
          setSentAgain(true);
          setWait(WAIT);
        })}
      >
        {wait > 0 ? `New code in ${wait} seconds` : "Send a new code"}
      </button>
    </form>
  );
}
