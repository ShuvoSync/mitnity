import type { Metadata } from "next";
import Link from "next/link";
import { Filters } from "@/features/events/Filters";
import { price } from "@/lib/money";
import { EventTicket } from "@/parts/EventTicket";
import { Empty, Note } from "@/parts/Messages";
import { Page } from "@/parts/Page";
import { discover } from "@/server/public";

export const metadata: Metadata = { title: "Search events" };

const ALLOWED = ["search", "category", "format", "free", "city", "page"];

export default async function SearchPage({ searchParams }: PageProps<"/search">) {
  const query: Record<string, string> = {};
  for (const [name, value] of Object.entries(await searchParams)) {
    if (ALLOWED.includes(name) && typeof value === "string" && value) query[name] = value;
  }
  const found = await discover(query);
  const page = Number(query.page) || 1;
  const toPage = (number: number) => `/search?${new URLSearchParams({ ...query, page: String(number) })}`;
  return (
    <Page search={query.search}>
      <h1 className="m-title">{query.search ? `“${query.search}”` : "All events"}</h1>
      <Filters query={query} />
      {!found && <Note kind="bad">{page > 1 ? "There are no more events." : "We could not load the events. Reload the page to try again."}</Note>}
      {found?.count === 0 && (
        <Empty title="No events found" text="Try fewer words, or remove a filter.">
          <Link className="m-btn" href="/search">Show all events</Link>
        </Empty>
      )}
      {found && found.count > 0 && (
        <>
          <p className="m-dim">{found.count === 1 ? "1 event" : `${found.count} events`}</p>
          <div className="m-tickets">
            {found.results.map((event) => (
              <EventTicket key={event.slug} event={event} href={`/e/${event.slug}`} stubText={price(event.from_price, event.currency)} />
            ))}
          </div>
          <div className="m-row">
            {page > 1 && <Link className="m-btn m-btn--soft" href={toPage(page - 1)}>Earlier events</Link>}
            {found.next && <Link className="m-btn m-btn--soft" href={toPage(page + 1)}>Later events</Link>}
          </div>
        </>
      )}
    </Page>
  );
}
