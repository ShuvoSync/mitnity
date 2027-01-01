"use client";
import Link from "next/link";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import { ApiError } from "@/lib/errors";
import { contact } from "@/lib/links";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { CodeForm } from "./CodeForm";

/** A full page load, so that the top bar also knows about the login. */
export const enter = (next: string) => window.location.assign(next);

export function Login({ next }: { next: string }) {
  const { busy, error, fields, run } = useAction();
  const [code, setCode] = useState<{ id: string; sentTo: string } | null>(null);
  const more = next === "/" ? "" : `?next=${encodeURIComponent(next)}`;

  if (code) {
    return (
      <section className="m-card m-card--stack">
        <h1 className="m-card-big">First, confirm that it is you</h1>
        <CodeForm path="auth/account-verify" id={code.id} sentTo={code.sentTo} button="Confirm and log in" onDone={() => enter(next)} />
      </section>
    );
  }
  return (
    <section className="m-card m-card--stack">
      <h1 className="m-card-big">Log in</h1>
      <form
        className="m-stack"
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          const who = String(form.get("contact"));
          void run(async () => {
            try {
              await api("login", { method: "POST", body: { ...contact(who), password: form.get("password") } });
              enter(next);
            } catch (problem) {
              // The password was right, but the account was never confirmed: a code is on its way.
              const body = problem instanceof ApiError ? (problem.body as { verification_id?: string } | null) : null;
              if (!(problem instanceof ApiError) || problem.code !== "unverified" || !body?.verification_id) throw problem;
              setCode({ id: body.verification_id, sentTo: who });
            }
          });
        }}
      >
        <Field label="Email or phone" name="contact" autoComplete="username" required autoFocus
          help="Write a phone number with the country code, such as +971." error={fields.email ?? fields.phone} />
        <Field label="Password" name="password" type="password" autoComplete="current-password" required error={fields.password} />
        {error && !Object.keys(fields).length && (
          <Note kind="bad">{error.code === "invalid_credentials" ? "The email, phone or password is not right." : error.message}</Note>
        )}
        <button className="m-btn m-btn--wide" disabled={busy}>Log in</button>
      </form>
      <div className="m-row">
        <Link className="m-btn m-btn--text" href="/forgot">Forgot password</Link>
        <Link className="m-btn m-btn--text m-push" href={`/signup${more}`}>Sign up</Link>
      </div>
    </section>
  );
}
