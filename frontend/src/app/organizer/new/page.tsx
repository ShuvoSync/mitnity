import type { Metadata } from "next";
import { EventForm } from "@/features/organizer/EventForm";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Create event" };

export default function NewEventPage() {
  return <Page form><h1 className="m-title">Create event</h1><EventForm /></Page>;
}
