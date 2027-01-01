import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { GetTickets } from "@/features/events/GetTickets";
import { look } from "@/lib/categories";
import { eventTime } from "@/lib/dates";
import { mediaPath } from "@/lib/links";
import { price } from "@/lib/money";
import type { EventDetail } from "@/lib/types";
import { CopyLink } from "@/parts/CopyLink";
import { placeOf } from "@/parts/EventTicket";
import { Icon } from "@/parts/Icon";
import { Label } from "@/parts/Messages";
import { isLoggedIn, Page } from "@/parts/Page";
import { Picture } from "@/parts/Picture";
import { getEvent } from "@/server/public";

export async function generateMetadata({ params }: PageProps<"/e/[slug]">): Promise<Metadata> {
  const event = await getEvent((await params).slug).catch(() => null);
  if (!event) return { title: "Event" };
  const text = `${eventTime(event).day}. ${placeOf(event)}. ${event.description}`.slice(0, 160);
  return {
    title: event.title,
    description: text,
    openGraph: { title: event.title, description: text },
    robots: { index: event.visibility === "public" }, // unlisted means: only for people with the link
  };
}

const ended = (event: EventDetail) => Date.parse(event.ends_at) < Date.now();

export default async function EventPage({ params }: PageProps<"/e/[slug]">) {
  const event = await getEvent((await params).slug);
  if (!event) notFound();
  const { css, name, picture } = look(event.category);
  const time = eventTime(event);
  const photo = mediaPath(event.cover_image);
  const open = event.status === "published" && !ended(event);
  const onSale = event.ticket_types.filter((kind) => kind.on_sale);
  const cheapest = onSale.reduce<number | null>((low, kind) => (low === null ? Number(kind.price) : Math.min(low, Number(kind.price))), null);
  return (
    <Page
      bottom={open && cheapest !== null ? (
        <div className="m-buy">
          <span className="m-price">{cheapest > 0 && onSale.length > 1 ? "From " : ""}{price(cheapest, event.currency)}</span>
          <a className="m-btn" href="#tickets"><Icon name="ticket" />Get tickets</a>
        </div>
      ) : undefined}
    >
      <div className="m-split">
        <article className={`m-stack ${css}`}>
          <div className="m-cover">{photo ? <img className="m-photo" src={photo} alt="" /> : <Picture name={picture} />}</div>
          <div className="m-row">
            <Label>{name}</Label>
            {event.status === "cancelled" && <Label kind="bad">Cancelled</Label>}
            {event.status === "published" && ended(event) && <Label>This event has ended</Label>}
          </div>
          <h1 className="m-title">{event.title}</h1>
          <div>
            <div className="m-fact"><Icon name="calendar" /><span><span className="m-strong">{time.day}</span>, {time.hours} ({time.zone})</span></div>
            <div className="m-fact"><Icon name="place" />{placeOf(event)}</div>
          </div>
          {event.description && <p className="m-text">{event.description}</p>}
          <div className="m-row"><CopyLink path={`/e/${event.slug}`} /></div>
        </article>
        <aside className="m-split__side" id="tickets">
          <GetTickets event={event} open={open} loggedIn={await isLoggedIn()} />
        </aside>
      </div>
    </Page>
  );
}
