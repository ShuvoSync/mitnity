import { eventTime } from "@/lib/dates";
import type { PublicEvent } from "@/lib/types";
import { placeOf } from "@/parts/EventTicket";
import { Icon } from "@/parts/Icon";

/** When and where. */
export function EventFacts({ event }: { event: PublicEvent }) {
  const time = eventTime(event);
  return (
    <div>
      <div className="m-fact"><Icon name="calendar" />{time.day}, {time.hours} ({time.zone})</div>
      <div className="m-fact"><Icon name="place" />{placeOf(event)}</div>
    </div>
  );
}
