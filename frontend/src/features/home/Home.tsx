"use client";
import Link from "next/link";
import { useEffect, useRef, useState, type ReactNode } from "react";
import { useApi } from "@/lib/api";
import { look } from "@/lib/categories";
import type { Day } from "@/lib/dates";
import { price } from "@/lib/money";
import type { Category, FoundEvent, Page } from "@/lib/types";
import { EventTicket } from "@/parts/EventTicket";
import { Empty, LoadState } from "@/parts/Messages";
import { Picture } from "@/parts/Picture";
import { SearchBar } from "@/parts/SearchBar";
import { TypeTickets, type TypeCount } from "./TypeTickets";
import { Week } from "./Week";

type Props = {
  bar: ReactNode;
  menu: ReactNode;
  days: Day[];
  dots: Record<string, string[]>;
  counts: TypeCount[];
  coming: Page<FoundEvent> | null;
};

export function Home({ bar, menu, days, dots, counts, coming }: Props) {
  const page = useRef<HTMLDivElement>(null);
  const search = useRef<HTMLDivElement>(null);
  const [docked, setDocked] = useState(false); // the search bar moved to the top
  const [moved, setMoved] = useState(false);
  const [day, setDay] = useState<Day | null>(null);
  const [type, setType] = useState<Category | null>(null);

  useEffect(() => {
    function place() {
      if (!page.current || !search.current) return;
      setDocked(search.current.getBoundingClientRect().top < 72);
      setMoved(page.current.getBoundingClientRect().top < -12);
    }
    document.addEventListener("scroll", place, { passive: true });
    place();
    return () => document.removeEventListener("scroll", place);
  }, []);

  const query = new URLSearchParams();
  if (day) {
    query.set("starts_after", day.starts);
    query.set("starts_before", day.ends);
  }
  if (type) query.set("category", type);
  const filtered = day || type;
  // Without a choice the server already sent the list, unless the API was away then.
  const chosen = useApi<Page<FoundEvent>>(filtered || !coming ? `discover?${query}` : null);
  const list = filtered || !coming ? chosen.data : coming;
  const title = [type ? look(type).short : "", day ? `on ${day.long}` : ""].filter(Boolean).join(" ");

  return (
    <div ref={page} className={`m-page m-home m-fill ${docked ? "m-docked" : ""} ${moved ? "m-moved" : ""}`}>
      {bar}
      <main className="m-wrap m-main">
        <section className="m-hero">
          <Picture name="mic" className="m-hero__left" />
          <Picture name="ticket" className="m-hero__right" />
          <h1 className="m-display">Find it. Book it.<br />Go.</h1>
          <p className="m-lead">Your ticket comes by email, ready to scan at the door.</p>
          <div ref={search} className="m-hero__search"><SearchBar big /></div>
        </section>

        <div className="m-stack">
          <Week days={days} dots={dots} chosen={day} onChoose={setDay} />
          <TypeTickets types={counts} chosen={type} onChoose={setType} />
        </div>

        <section className="m-section" aria-live="polite">
          <div className="m-row">
            <h2 className="m-heading">{filtered ? title.charAt(0).toUpperCase() + title.slice(1) : "Coming up"}</h2>
            {filtered && (
              <button className="m-btn m-btn--text m-push" type="button" onClick={() => { setDay(null); setType(null); }}>
                Show all
              </button>
            )}
          </div>
          {!list && <LoadState error={chosen.error} reload={chosen.reload} />}
          {list && list.results.length > 0 && (
            <div className="m-tickets">
              {list.results.map((event) => (
                <EventTicket key={event.slug} event={event} href={`/e/${event.slug}`} stubText={price(event.from_price, event.currency)} />
              ))}
            </div>
          )}
          {list?.results.length === 0 && (
            <Empty
              picture={type ? look(type).picture : "ticket"}
              title={filtered ? "Nothing here yet" : "No events yet"}
              text={filtered ? "Try another day or event type." : "Be the first: make an event and share it."}
            >
              {filtered
                ? <button className="m-btn" type="button" onClick={() => { setDay(null); setType(null); }}>Show all events</button>
                : <Link className="m-btn" href="/organizer/new">Create event</Link>}
            </Empty>
          )}
          {list?.next && !day && (
            <div className="m-row"><Link className="m-btn m-btn--soft" href={`/search${type ? `?category=${type}` : ""}`}>Show more events</Link></div>
          )}
        </section>
      </main>
      {menu}
    </div>
  );
}
