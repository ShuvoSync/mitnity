import type { Metadata } from "next";
import Link from "next/link";
import { MyTickets } from "@/features/orders/MyTickets";
import { Empty } from "@/parts/Messages";
import { isLoggedIn, Page } from "@/parts/Page";

export const metadata: Metadata = { title: "My tickets" };

export default async function MyTicketsPage() {
  return (
    <Page>
      <h1 className="m-title">My tickets</h1>
      {(await isLoggedIn()) ? <MyTickets /> : (
        <Empty title="Your tickets are in your email" text="Open the link in the email to see them. Or log in with the same email address to see all of them here.">
          <Link className="m-btn" href="/login?next=/my-tickets">Log in</Link>
        </Empty>
      )}
    </Page>
  );
}
