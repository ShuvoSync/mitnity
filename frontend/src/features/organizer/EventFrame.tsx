"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { createContext, useContext, type ReactNode } from "react";
import { useApi } from "@/lib/api";
import type { MyEvent } from "@/lib/types";
import { Icon, type IconName } from "@/parts/Icon";
import { Empty, LoadState } from "@/parts/Messages";
import { StatusLabel } from "./MyEvents";

type Shared = { event: MyEvent; setEvent: (event: MyEvent) => void };
const Context = createContext<Shared | null>(null);

/** The event of this page. Loaded once for all pages in the menu. */
export function useMyEvent(): Shared {
  const shared = useContext(Context);
  if (!shared) throw new Error("useMyEvent only works inside EventFrame");
  return shared;
}

const MENU: [path: string, name: string, icon: IconName][] = [
  ["", "Overview", "home"],
  ["/edit", "Edit", "edit"],
  ["/tickets", "Ticket types", "ticket"],
  ["/orders", "Orders", "calendar"],
  ["/guests", "Guests", "guests"],
  ["/helpers", "Helpers", "account"],
  ["/sales", "Sales", "download"],
];

/** Menu on the left, content on the right. */
export function EventFrame({ id, children }: { id: string; children: ReactNode }) {
  const { data: event, error, status, reload, setData } = useApi<MyEvent>(`events/${encodeURIComponent(id)}`);
  const path = usePathname();
  const start = `/organizer/${id}`;
  if (status === 404) {
    return <Empty title="Event not found" text="It was deleted, or it belongs to another account."><Link className="m-btn" href="/organizer">My events</Link></Empty>;
  }
  if (!event) return <LoadState error={error} reload={reload} />;
  return (
    <Context value={{ event, setEvent: setData }}>
      <div>
        <Link className="m-link m-link--start" href="/organizer"><Icon name="back" />My events</Link>
        <h1 className="m-title">{event.title}</h1>
      </div>
      <div className="m-row">
        <StatusLabel event={event} />
        {event.status === "published" && <Link className="m-btn m-btn--soft" href={`/door/${id}`}><Icon name="scan" />Check in guests</Link>}
      </div>
      <div className="m-split m-split--menu">
        <nav className="m-menu m-split__side" aria-label="Event">
          {MENU.map(([end, name, icon]) => (
            <Link key={name} href={start + end} aria-current={path === start + end ? "page" : undefined}><Icon name={icon} />{name}</Link>
          ))}
        </nav>
        <div className="m-stack m-stack--narrow">{children}</div>
      </div>
    </Context>
  );
}
