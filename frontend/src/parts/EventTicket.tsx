import Link from "next/link";
import type { ReactNode } from "react";
import { look } from "@/lib/categories";
import { shortTime, stub } from "@/lib/dates";
import { mediaPath } from "@/lib/links";
import type { PublicEvent } from "@/lib/types";
import { Picture } from "./Picture";

type Props = {
  event: PublicEvent;
  href: string;
  /** What the stub says under the date: a price, or a number of tickets. */
  stubText?: string;
  label?: ReactNode;
  off?: boolean;
};

/** The wide ticket. Use it for every list of events. */
export function EventTicket({ event, href, stubText, label, off = false }: Props) {
  const { css, picture } = look(event.category);
  const date = stub(event.starts_at, event.timezone);
  const photo = mediaPath(event.cover_image);
  return (
    <Link className={`m-ticket ${css} ${off ? "m-ticket--off" : ""}`} href={href}>
      <span className="m-ticket__pic">{photo ? <img className="m-photo" src={photo} alt="" loading="lazy" /> : <Picture name={picture} />}</span>
      <span className="m-ticket__text">
        <strong className="m-card-title">{event.title}</strong>
        <span className="m-dim">
          {shortTime(event.starts_at, event.timezone)}
          <br />
          {placeOf(event)}
        </span>
        {label && <span>{label}</span>}
      </span>
      <span className="m-ticket__stub">
        <span className="m-dim">{date.weekday}</span>
        <strong className="m-ticket__date">{date.day}</strong>
        {stubText && <span className="m-price">{stubText}</span>}
      </span>
    </Link>
  );
}

export function placeOf(event: Pick<PublicEvent, "format" | "venue" | "city">) {
  if (event.format === "online") return "Online";
  return [event.venue, event.city].filter(Boolean).join(", ") || "Place not announced yet";
}
