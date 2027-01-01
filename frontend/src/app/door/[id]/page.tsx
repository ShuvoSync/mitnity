import type { Metadata } from "next";
import { Door } from "@/features/door/Door";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Check in" };

export default async function DoorPage({ params }: PageProps<"/door/[id]">) {
  return <Page form><Door eventId={(await params).id} /></Page>;
}
