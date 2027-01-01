"use client";
import { useState } from "react";
import { api, useAction } from "@/lib/api";
import { mediaPath } from "@/lib/links";
import type { User } from "@/lib/types";
import { Field, Select } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { PhotoField } from "@/parts/PhotoField";

const COUNTRIES: [string, string][] = [ // accounts/choices.py
  ["AE", "United Arab Emirates"], ["BD", "Bangladesh"], ["IN", "India"], ["PK", "Pakistan"],
  ["US", "United States"], ["UK", "United Kingdom"], ["CA", "Canada"],
];

export function Profile({ user, onSaved }: { user: User; onSaved: () => void }) {
  const { busy, error, fields, run } = useAction();
  const [saved, setSaved] = useState(false);
  const photo = mediaPath(user.profile?.profile_picture ?? null);
  return (
    <section className="m-card m-card--stack">
      <h2 className="m-card-title">About you</h2>
      <form
        className="m-stack"
        onChange={() => setSaved(false)}
        onSubmit={(event) => {
          event.preventDefault();
          const form = new FormData(event.currentTarget);
          const picture = form.get("profile_picture");
          if (picture instanceof File && !picture.size) form.delete("profile_picture");
          const country = form.get("country");
          form.delete("country");
          void run(async () => {
            await api("profile", { method: "PATCH", body: form });
            if (country !== user.country) await api("user-details", { method: "PATCH", body: { country } });
            setSaved(true);
            onSaved();
          });
        }}
      >
        <PhotoField name="profile_picture" label="Photo" current={photo} round error={fields.profile_picture} />
        <Field label="First name" name="first_name" autoComplete="given-name" maxLength={30} defaultValue={user.profile?.first_name} error={fields.first_name} />
        <Field label="Last name" name="last_name" autoComplete="family-name" maxLength={30} defaultValue={user.profile?.last_name} error={fields.last_name} />
        <Select label="Country" name="country" options={COUNTRIES} defaultValue={user.country} error={fields.country} />
        {error && <Note kind="bad">{error.message}</Note>}
        {saved && <Note kind="ok">Saved.</Note>}
        <button className="m-btn m-btn--wide" disabled={busy}>Save</button>
      </form>
    </section>
  );
}
