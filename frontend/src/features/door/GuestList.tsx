"use client";
import { useEffect, useState } from "react";
import { api, useAction, useApi } from "@/lib/api";
import { shortTime } from "@/lib/dates";
import type { Guest, Page } from "@/lib/types";
import { Field } from "@/parts/Field";
import { Icon } from "@/parts/Icon";
import { Label, LoadState, Note } from "@/parts/Messages";
import { Pages } from "../organizer/Orders";

type Props = { eventId: string; canCheckIn?: boolean; canDownload?: boolean; timezone?: string; onCheckIn?: () => void };

/** One row for each ticket, with search. */
export function GuestList({ eventId, canCheckIn = false, canDownload = false, timezone, onCheckIn }: Props) {
  const path = `events/${eventId}`;
  const [typed, setTyped] = useState("");
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const { data, error, reload } = useApi<Page<Guest>>(`${path}/guests?${new URLSearchParams({ search, page: String(page) })}`);
  const checkIn = useAction();

  // Search when the person stops typing.
  useEffect(() => {
    const timer = setTimeout(() => { setSearch(typed.trim()); setPage(1); }, 300);
    return () => clearTimeout(timer);
  }, [typed]);

  return (
    <section className="m-card m-card--stack">
      <div className="m-row">
        <h2 className="m-card-title">Guests</h2>
        {canDownload && <a className="m-btn m-btn--text m-push" href={`/bff/${path}/guests/export`}><Icon name="download" />Download list</a>}
      </div>
      <Field label="Find a guest" type="search" placeholder="Name or email" value={typed} onChange={(e) => setTyped(e.target.value)} />
      {checkIn.error && <Note kind="bad">{checkIn.error.message}</Note>}
      {!data && <LoadState error={error} reload={reload} />}
      {data?.count === 0 && <p className="m-dim">{search ? "Nobody with this name or email." : "No guests yet."}</p>}
      {data && data.count > 0 && (
        <div className="m-rows">
          {data.results.map((guest) => (
            <div key={guest.id}>
              <div className="m-rows__text">
                <strong className="m-strong">{guest.name}</strong>
                <div className="m-small m-dim m-break">{guest.email}</div>
                <div className="m-small m-dim">{guest.ticket_type}{guest.checked_in_at && timezone && `, came ${shortTime(guest.checked_in_at, timezone)}`}</div>
              </div>
              {guest.status === "cancelled" ? <Label kind="bad">Cancelled</Label>
                : guest.checked_in_at ? <Label kind="ok">Checked in</Label>
                : canCheckIn && (
                  <button className="m-btn m-btn--soft" type="button" disabled={checkIn.busy} aria-label={`Check in ${guest.name}`}
                    onClick={() => checkIn.run(async () => {
                      await api(`${path}/check-in`, { method: "POST", body: { guest_id: guest.id } });
                      reload();
                      onCheckIn?.();
                    })}>
                    Check in
                  </button>
                )}
            </div>
          ))}
        </div>
      )}
      {data && <Pages page={page} next={data.next} onChange={setPage} />}
    </section>
  );
}
