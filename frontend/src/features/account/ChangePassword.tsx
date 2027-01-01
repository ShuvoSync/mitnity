"use client";
import { api, useAction } from "@/lib/api";
import { Field } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { NewPassword } from "./NewPassword";

export function ChangePassword() {
  const { busy, error, fields, run } = useAction();
  return (
    <section className="m-card m-card--stack">
      <h2 className="m-card-title">Password</h2>
      <p className="m-dim">After this you log in again, on every device.</p>
      <form
        className="m-stack"
        onSubmit={(event) => {
          event.preventDefault();
          const body = Object.fromEntries(new FormData(event.currentTarget));
          void run(async () => {
            await api("change-password", { method: "PUT", body });
            window.location.assign("/login?next=/account");
          });
        }}
      >
        <Field label="Password now" name="old_password" type="password" autoComplete="current-password" required error={fields.old_password} />
        <NewPassword names={["new_password", "re_new_password"]} fields={fields} />
        {error && !Object.keys(fields).length && <Note kind="bad">{error.message}</Note>}
        <button className="m-btn m-btn--wide" disabled={busy}>Change password</button>
      </form>
    </section>
  );
}
