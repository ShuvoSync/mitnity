import { describe, expect, it } from "vitest";
import { clock, dayKey, eventTime, fromLocalInput, toLocalInput, weekFrom } from "./dates";
import { readError } from "./errors";
import { contact, mediaPath, safeNext, webLink } from "./links";
import { money, price } from "./money";

describe("dates", () => {
  const time = "2027-01-15T20:30:00Z"; // already Saturday in Dubai
  it("shows the time of the event, not of the reader", () => {
    expect(dayKey(time, "Asia/Dubai")).toBe("2027-01-16");
    expect(clock(time, "Asia/Dubai")).toBe("12:30 am");
    expect(clock("2027-01-15T08:00:00Z", "Asia/Dubai")).toBe("12:00 pm");
  });
  it("writes one day or two", () => {
    const event = { starts_at: "2027-01-15T16:00:00Z", ends_at: "2027-01-15T19:00:00Z", timezone: "Asia/Dubai" };
    expect(eventTime(event)).toEqual({ day: "Friday 15 January 2027", hours: "8:00 pm to 11:00 pm", zone: "Dubai time" });
    expect(eventTime({ ...event, ends_at: "2027-01-15T22:00:00Z" }).hours).toBe("8:00 pm to 16 Jan, 2:00 am");
  });
  it("reads what someone typed, also around a clock change", () => {
    expect(fromLocalInput("2027-01-16T20:00", "Asia/Dubai")).toBe("2027-01-16T16:00:00.000Z");
    expect(fromLocalInput("2027-01-16T20:00", "Asia/Kolkata")).toBe("2027-01-16T14:30:00.000Z");
    for (const local of ["2027-03-28T00:30", "2027-03-28T03:30", "2027-10-31T12:00", "2027-07-01T09:15"]) {
      expect(toLocalInput(fromLocalInput(local, "Europe/London"), "Europe/London")).toBe(local);
    }
  });
  it("makes a week from today, over the end of a month", () => {
    const week = weekFrom(new Date("2027-01-28T21:00:00Z"), "Asia/Dubai");
    expect(week.map((day) => day.day)).toEqual(["29", "30", "31", "1", "2", "3", "4"]);
    expect(week[0]).toMatchObject({ weekday: "Fri", starts: "2027-01-28T20:00:00.000Z", ends: "2027-01-29T19:59:59.000Z" });
  });
});

describe("money", () => {
  it("is short but exact", () => {
    expect(price("0.00", "AED")).toBe("Free");
    expect(price(null, "")).toBe("Free");
    expect(price("80.00", "AED")).toBe("AED 80");
    expect(money("1250.50", "AED")).toBe("AED 1,250.50");
    expect(money(0.1 + 0.2, "USD")).toBe("USD 0.30");
    expect(money("0.00", "AED")).toBe("AED 0");
  });
});

describe("links", () => {
  it("never sends people to another site after login", () => {
    expect(safeNext("/organizer/new?a=1")).toBe("/organizer/new?a=1");
    for (const bad of ["https://evil.example", "//evil.example", "/\\evil.example", "/\t/evil.example", "javascript:alert(1)", "", null]) {
      expect(safeNext(bad)).toBe("/");
    }
  });
  it("shows uploads from this site only", () => {
    expect(mediaPath("http://backend:8000/media/events/a.png")).toBe("/media/events/a.png");
    expect(mediaPath("http://x/other/a.png")).toBe(null);
    expect(webLink("javascript:alert(1)")).toBe(null);
  });
  it("knows an email from a phone", () => {
    expect(contact(" a@b.com ")).toEqual({ email: "a@b.com" });
    expect(contact("+971 50 123 4567")).toEqual({ phone: "+971 50 123 4567" });
  });
});

describe("errors", () => {
  it("finds the words in every kind of answer", () => {
    expect(readError(409, { detail: "This event is full.", code: "event_full" })).toMatchObject({ message: "This event is full.", code: "event_full" });
    expect(readError(400, { email: ["Enter a valid email."] })).toMatchObject({ fields: { email: "Enter a valid email." }, message: "Check the marked fields." });
    expect(readError(400, { non_field_errors: ["Passwords do not match."] }).message).toBe("Passwords do not match.");
    expect(readError(400, { items: [{}, { quantity: ["Too many."] }] }).fields.items).toBe("Too many.");
    expect(readError(429, { detail: "Request was throttled." }, "38").message).toContain("38 seconds");
    expect(readError(500, { request_id: "abc123" }).message).toContain("abc123");
    expect(readError(502, null).message).toContain("our side");
  });
});
