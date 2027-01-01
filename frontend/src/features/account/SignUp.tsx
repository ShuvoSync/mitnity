"use client";
import Link from "next/link";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import { contact } from "@/lib/links";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { CodeForm } from "./CodeForm";
import { enter } from "./Login";
import { NewPassword } from "./NewPassword";

type Registered = { verification: { id: string }; code_sent: boolean };

export function SignUp({ next }: { next: string }) {
  const { busy, error, fields, run } = useAction();
  const [code, setCode] = useState<{ id: string; sentTo: string; sent: boolean } | null>(null);
  const more = next === "/" ? "" : `?next=${encodeURIComponent(next)}`;

  if (code) {
    return (
      <section className="m-card m-card--stack">
        <h1 className="m-card-big">Enter your code</h1>
        {!code.sent && <Note kind="warn">The code could not be sent yet. Ask for a new one in a minute.</Note>}
        <CodeForm path="auth/account-verify" id={code.id} sentTo={code.sentTo} button="Confirm and continue" onDone={() => enter(next)} />
      </section>
    );
  }
  return (
    <section className="m-card m-card--stack">
      <h1 className="m-card-big">Make an account</h1>
      <p className="m-dim">You need one to make events. To get tickets, your email address is enough.</p>
      <form
        className="m-stack"
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          const who = String(form.get("contact"));
          void run(async () => {
            const made = await api<Registered>("register", {
              method: "POST",
              body: { ...contact(who), password: form.get("password"), re_password: form.get("re_password") },
            });
            setCode({ id: made.verification.id, sentTo: who, sent: made.code_sent });
          });
        }}
      >
        <Field label="Email or phone" name="contact" autoComplete="username" required autoFocus
          help="Write a phone number with the country code, such as +971." error={fields.email ?? fields.phone} />
        <NewPassword names={["password", "re_password"]} fields={fields} />
        {error && !Object.keys(fields).length && <Note kind="bad">{error.message}</Note>}
        <button className="m-btn m-btn--wide" disabled={busy}>Sign up</button>
      </form>
      <div className="m-row"><span className="m-dim">Do you have an account?</span><Link className="m-btn m-btn--text" href={`/login${more}`}>Log in</Link></div>
    </section>
  );
}
