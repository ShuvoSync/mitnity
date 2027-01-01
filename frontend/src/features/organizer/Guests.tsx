"use client";
import { GuestList } from "../door/GuestList";
import { useMyEvent } from "./EventFrame";

export function Guests() {
  const { event } = useMyEvent();
  return <GuestList eventId={event.id} timezone={event.timezone} canDownload canCheckIn={event.status === "published"} />;
}
