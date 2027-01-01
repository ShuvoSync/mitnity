import type { Metadata } from "next";
import { Account } from "@/features/account/Account";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Account" };

export default function AccountPage() {
  return <Page form><Account /></Page>;
}
