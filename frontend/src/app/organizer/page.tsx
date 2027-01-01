import type { Metadata } from "next";
import { MyEvents } from "@/features/organizer/MyEvents";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "My events" };

export default function OrganizerPage() {
  return <Page><MyEvents /></Page>;
}
