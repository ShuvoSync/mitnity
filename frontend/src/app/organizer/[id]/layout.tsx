import type { Metadata } from "next";
import { EventFrame } from "@/features/organizer/EventFrame";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "My event" };

export default async function EventLayout({ children, params }: LayoutProps<"/organizer/[id]">) {
  return <Page><EventFrame id={(await params).id}>{children}</EventFrame></Page>;
}
