"use client";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { api, useAction } from "@/lib/api";
import { CATEGORIES } from "@/lib/categories";
import { fromLocalInput, toLocalInput, zoneName } from "@/lib/dates";
import { mediaPath } from "@/lib/links";
import type { MyEvent } from "@/lib/types";
import { Field, Select, TextArea } from "@/parts/Field";
import { Note } from "@/parts/Messages";
import { PhotoField } from "@/parts/PhotoField";

const CURRENCIES: [string, string][] = [ // events/models.py
  ["", "No paid tickets"], ["AED", "AED, UAE dirham"], ["BDT", "BDT, Bangladeshi taka"], ["CAD", "CAD, Canadian dollar"],
  ["EUR", "EUR, Euro"], ["GBP", "GBP, British pound"], ["INR", "INR, Indian rupee"], ["PKR", "PKR, Pakistani rupee"], ["USD", "USD, US dollar"],
];
const TYPES = Object.entries(CATEGORIES).map(([value, { name }]): [string, string] => [value, name]);

/** For a new event and for changing one. */
export function EventForm({ event, onSaved }: { event?: MyEvent; onSaved?: (event: MyEvent) => void }) {
  const router = useRouter();
  const { busy, error, fields, run } = useAction();
  const [saved, setSaved] = useState(false);
  const [zone, setZone] = useState(event?.timezone ?? "Asia/Dubai");
  const [online, setOnline] = useState(event?.format === "online");
  const [start, setStart] = useState(event ? toLocalInput(event.starts_at, event.timezone) : "");
  const [end, setEnd] = useState(event ? toLocalInput(event.ends_at, event.timezone) : "");

  const [allZones, setAllZones] = useState<string[]>([]);

  // Only in the browser, because the server may know other names. A new event starts
  // with the time zone of this computer.
  useEffect(() => {
    setAllZones(Intl.supportedValuesOf("timeZone"));
    if (!event) setZone(Intl.DateTimeFormat().resolvedOptions().timeZone || "Asia/Dubai");
  }, [event]);
  const zones = useMemo(
    () => [...new Set([zone, ...allZones])].sort().map((z): [string, string] => [z, `${zoneName(z)} (${z.split("/")[0]})`]),
    [zone, allZones],
  );

  function save(form: FormData) {
    const text = (name: string) => String(form.get(name) ?? "").trim();
    const photo = form.get("cover_image");
    const body = {
      title: text("title"), description: text("description"), category: text("category"),
      format: text("format"), visibility: text("visibility"), city: text("city"),
      venue: online ? "" : text("venue"), online_url: online ? text("online_url") : "",
      timezone: zone, starts_at: fromLocalInput(start, zone), ends_at: fromLocalInput(end, zone),
      capacity: text("capacity") ? Number(text("capacity")) : null, currency: text("currency"),
    };
    return run(async () => {
      let result = await api<MyEvent>(event ? `events/${event.id}` : "events", { method: event ? "PATCH" : "POST", body });
      let photoFailed = false;
      if (photo instanceof File && photo.size) {
        const upload = new FormData();
        upload.set("cover_image", photo);
        try {
          result = await api<MyEvent>(`events/${result.id}`, { method: "PATCH", body: upload });
        } catch (problem) {
          if (event) throw problem;
          photoFailed = true; // the event exists now, so do not ask to create it again
        }
      }
      if (!event) return router.push(`/organizer/${result.id}${photoFailed ? "/edit?photo=failed" : ""}`);
      setSaved(true);
      onSaved?.(result);
    });
  }

  return (
    <form className="m-form" onChange={() => setSaved(false)} onSubmit={(e) => { e.preventDefault(); void save(new FormData(e.currentTarget)); }}>
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">What</h2>
        <div className="m-stack">
          <Field label="Name of the event" name="title" required maxLength={120} defaultValue={event?.title} error={fields.title} />
          <Select label="Type" name="category" options={TYPES} defaultValue={event?.category ?? "music"} error={fields.category} />
          <TextArea label="Description" name="description" maxLength={10000} defaultValue={event?.description} error={fields.description} />
          <PhotoField label="Photo" name="cover_image" current={mediaPath(event?.cover_image ?? null)} error={fields.cover_image} />
        </div>
      </section>
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">When</h2>
        <div className="m-stack">
          <Field label="Starts" type="datetime-local" required value={start} error={fields.starts_at}
            onChange={(e) => {
              setStart(e.target.value);
              // Two hours is a good guess, until someone chooses an end.
              if (e.target.value && (!end || end <= e.target.value)) setEnd(toLocalInput(new Date(Date.parse(`${e.target.value}:00Z`) + 7_200_000), "UTC"));
            }} />
          <Field label="Ends" type="datetime-local" required min={start} value={end} onChange={(e) => setEnd(e.target.value)} error={fields.ends_at} />
          <Select label="Time zone" options={zones} value={zone} onChange={(e) => setZone(e.target.value)} help="The times above are in this time zone." error={fields.timezone} />
        </div>
      </section>
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">Where</h2>
        <div className="m-stack">
          <Select label="Kind of event" name="format" options={[["in_person", "In person"], ["online", "Online"]]}
            value={online ? "online" : "in_person"} onChange={(e) => setOnline(e.target.value === "online")} />
          {online
            ? <Field label="Online link" name="online_url" type="url" maxLength={500} placeholder="https://" defaultValue={event?.online_url}
                help="Only people with a ticket see it." error={fields.online_url} />
            : <Field label="Place" name="venue" maxLength={255} defaultValue={event?.venue} error={fields.venue} />}
          <Field label="City" name="city" maxLength={100} defaultValue={event?.city} error={fields.city} />
        </div>
      </section>
      <section className="m-card m-card--stack">
        <h2 className="m-card-title">Who can come</h2>
        <div className="m-stack">
          <Select label="Who can find it" name="visibility" defaultValue={event?.visibility ?? "public"}
            options={[["public", "Everyone, in the search"], ["unlisted", "Only people with the link"]]} />
          <Field label="Number of places" name="capacity" type="number" min={1} max={100000} defaultValue={event?.capacity ?? ""}
            help="For all ticket types together. Leave it empty for no limit." error={fields.capacity} />
          <Select label="Currency" name="currency" options={CURRENCIES} defaultValue={event?.currency ?? ""}
            help="Needed before you can set a price under Ticket types." error={fields.currency} />
        </div>
      </section>
      {error && <Note kind="bad">{error.message}</Note>}
      {saved && <Note kind="ok">Saved.</Note>}
      <button className="m-btn m-btn--wide" disabled={busy}>{event ? "Save changes" : "Create draft"}</button>
    </form>
  );
}
