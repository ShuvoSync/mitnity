"use client";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import { Dialog } from "@/parts/Dialog";
import { Field } from "@/parts/Field";

export function DeleteAccount() {
  const [open, setOpen] = useState(false);
  const { busy, error, fields, run, clear } = useAction();
  return (
    <div className="m-row">
      <button className="m-btn m-btn--text" type="button" onClick={() => setOpen(true)}>Delete my account</button>
      <Dialog title="Delete your account?" open={open} onClose={() => { setOpen(false); clear(); }}>
        <p className="m-dim">Your profile and your draft events are deleted for good. Tickets that you already have stay valid. You cannot undo this.</p>
        <form
          className="m-stack"
          onSubmit={(event) => {
            event.preventDefault();
            const password = new FormData(event.currentTarget).get("password");
            void run(async () => {
              await api("account/delete", { method: "POST", body: { password } });
              window.location.assign("/");
            });
          }}
        >
          <Field label="Your password" name="password" type="password" autoComplete="current-password" required error={fields.password ?? error?.message} />
          <div className="m-row">
            <button className="m-btn m-btn--soft" type="button" onClick={() => setOpen(false)}>Keep account</button>
            <button className="m-btn m-btn--bad" disabled={busy}>Delete account</button>
          </div>
        </form>
      </Dialog>
    </div>
  );
}
