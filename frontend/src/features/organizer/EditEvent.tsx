"use client";
import { useSearchParams } from "next/navigation";
import { Note } from "@/parts/Messages";
import { useMyEvent } from "./EventFrame";
import { EventForm } from "./EventForm";
import { hasEnded } from "./MyEvents";

export function EditEvent() {
  const { event, setEvent } = useMyEvent();
  const photoFailed = useSearchParams().get("photo") === "failed";
  if (event.status === "cancelled") return <Note>A cancelled event cannot be changed.</Note>;
  return (
    <>
      {photoFailed && <Note kind="bad">Your event is saved, but the photo is not. Choose it again below.</Note>}
      {event.status === "published" && !hasEnded(event) && <Note kind="warn">Guests get an email if you change the time, the place or the online link.</Note>}
      <EventForm event={event} onSaved={setEvent} />
    </>
  );
}
