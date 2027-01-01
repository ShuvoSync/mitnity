import type { Metadata } from "next";
import { TicketView } from "@/features/orders/TicketView";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Your ticket", robots: { index: false } };

export default async function TicketPage({ params }: PageProps<"/tickets/[code]">) {
  return <Page form bottom={null}><TicketView code={(await params).code} /></Page>;
}
