// The page behind the link in the emails. Opening it changes nothing, because email
// programs open links by themselves. Only the buttons do.
import type { Metadata } from "next";
import { OrderView } from "@/features/orders/OrderView";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Your order", robots: { index: false } };

export default async function OrderPage({ params }: PageProps<"/orders/[code]">) {
  return <Page form bottom={null}><OrderView code={(await params).code} /></Page>;
}
