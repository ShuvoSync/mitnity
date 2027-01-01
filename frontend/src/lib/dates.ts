// Times are always shown in the time zone of the event, never of the reader.
// The words are put together here, because browsers and servers do not all
// write dates in exactly the same way.

const formats = new Map<string, Intl.DateTimeFormat>();

function parts(time: string | Date, timeZone: string) {
  let format = formats.get(timeZone);
  if (!format) {
    format = new Intl.DateTimeFormat("en-GB", {
      timeZone, weekday: "long", year: "numeric", month: "long", day: "numeric",
      hour: "2-digit", minute: "2-digit", hourCycle: "h23",
    });
    formats.set(timeZone, format);
  }
  const found: Record<string, string> = {};
  for (const { type, value } of format.formatToParts(new Date(time))) found[type] = value;
  return found as Record<"weekday" | "year" | "month" | "day" | "hour" | "minute", string>;
}

const two = (value: string | number) => String(value).padStart(2, "0");
const MONTHS = ["January", "February", "March", "April", "May", "June", "July",
  "August", "September", "October", "November", "December"];

/** 2027-01-16 */
export function dayKey(time: string | Date, zone: string): string {
  const p = parts(time, zone);
  return `${p.year}-${two(MONTHS.indexOf(p.month) + 1)}-${two(p.day)}`;
}

/** 8:00 pm */
export function clock(time: string | Date, zone: string): string {
  const p = parts(time, zone);
  const hour = Number(p.hour);
  return `${hour % 12 || 12}:${p.minute} ${hour < 12 ? "am" : "pm"}`;
}

/** Friday 15 January 2027 */
export function longDay(time: string | Date, zone: string): string {
  const p = parts(time, zone);
  return `${p.weekday} ${p.day} ${p.month} ${p.year}`;
}

/** 15 Jan, 8:00 pm */
export function shortTime(time: string | Date, zone: string): string {
  const p = parts(time, zone);
  return `${p.day} ${p.month.slice(0, 3)}, ${clock(time, zone)}`;
}

/** For the stub of a ticket. */
export function stub(time: string | Date, zone: string) {
  const p = parts(time, zone);
  return { weekday: p.weekday.slice(0, 3), day: p.day, month: p.month.slice(0, 3), monthYear: `${p.month} ${p.year}` };
}

/** Two lines: the day, and from when to when. */
export function eventTime(event: { starts_at: string; ends_at: string; timezone: string }) {
  const { starts_at: start, ends_at: end, timezone: zone } = event;
  const sameDay = dayKey(start, zone) === dayKey(end, zone);
  return {
    day: longDay(start, zone),
    hours: `${clock(start, zone)} to ${sameDay ? clock(end, zone) : shortTime(end, zone)}`,
    zone: `${zoneName(zone)} time`,
  };
}

/** Asia/Dubai -> Dubai */
export const zoneName = (zone: string) => (zone.split("/").pop() ?? zone).replaceAll("_", " ");

/** 2027-01-16T20:00, which is what <input type="datetime-local"> needs. */
export function toLocalInput(time: string | Date, zone: string): string {
  const p = parts(time, zone);
  return `${dayKey(time, zone)}T${p.hour}:${p.minute}`;
}

/** The other way round: what someone typed, in the time zone of the event. */
export function fromLocalInput(local: string, zone: string): string {
  const wanted = Date.parse(`${local}:00Z`);
  let time = wanted;
  // Twice, because the first guess can be on the other side of a clock change.
  for (let i = 0; i < 2; i++) {
    time += wanted - Date.parse(`${toLocalInput(new Date(time), zone)}:00Z`);
  }
  return new Date(time).toISOString();
}

/** Seven days from today: key, short names, and the exact moments they start and end. */
export function weekFrom(now: Date, zone: string) {
  const today = dayKey(now, zone);
  return Array.from({ length: 7 }, (_, i) => {
    const noon = new Date(Date.parse(`${today}T12:00:00Z`) + i * 86_400_000);
    const key = noon.toISOString().slice(0, 10);
    const nextKey = new Date(noon.getTime() + 86_400_000).toISOString().slice(0, 10);
    return {
      key,
      ...stub(noon, "UTC"),
      long: longDay(noon, "UTC"),
      starts: fromLocalInput(`${key}T00:00`, zone),
      ends: new Date(Date.parse(fromLocalInput(`${nextKey}T00:00`, zone)) - 1000).toISOString(),
    };
  });
}
export type Day = ReturnType<typeof weekFrom>[number];
