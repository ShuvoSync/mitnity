"use client";
import Link from "next/link";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import { contact } from "@/lib/links";
import type { Sent } from "@/lib/types";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { CodeForm } from "./CodeForm";
import { NewPassword } from "./NewPassword";

/** Three steps: who, the code, the new password. */
export function ForgotPassword() {
  const { busy, error, fields, run } = useAction();
  const [who, setWho] = useState("");
  const [id, setId] = useState("");
  const [token, setToken] = useState("");
  const [done, setDone] = useState(false);

  const submit = (action: (form: FormData) => Promise<void>) => (event: React.FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    void run(() => action(form));
  };
  const problem = error && !Object.keys(fields).length && <Note kind="bad">{error.message}</Note>;

  return (
    <section className="m-card m-card--stack">
      <h1 className="m-card-big">{done ? "Your password is changed" : token ? "Choose a new password" : id ? "Enter your code" : "Forgot your password?"}</h1>
      {done ? (
        <Link className="m-btn m-btn--wide" href="/login">Log in</Link>
      ) : token ? (
        <form className="m-stack" onSubmit={submit(async (form) => {
          await api("auth/reset-password/confirm", {
            method: "POST",
            body: { reset_token: token, new_password: form.get("new_password"), re_new_password: form.get("re_new_password") },
          });
          setDone(true);
        })}>
          <NewPassword names={["new_password", "re_new_password"]} fields={fields} />
          {problem}
          <button className="m-btn m-btn--wide" disabled={busy}>Save new password</button>
        </form>
      ) : id ? (
        <CodeForm path="auth/reset-password/verify" id={id} sentTo={`${who}, if it has an account`} button="Continue" onDone={(answer) => setToken(answer.reset_token ?? "")} />
      ) : (
        <form className="m-stack" onSubmit={submit(async (form) => {
          const text = String(form.get("contact"));
          const sent = await api<Sent>("auth/reset-password", { method: "POST", body: contact(text) });
          setWho(text);
          setId(sent.verification_id);
        })}>
          <Field label="Email or phone" name="contact" autoComplete="username" required autoFocus
            help="We send you a code to choose a new password." error={fields.email ?? fields.phone} />
          {problem}
          <button className="m-btn m-btn--wide" disabled={busy}>Send code</button>
        </form>
      )}
    </section>
  );
}
