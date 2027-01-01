import type { Metadata } from "next";
import { ForgotPassword } from "@/features/account/ForgotPassword";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Forgot password" };

export default function ForgotPage() {
  return <Page form><ForgotPassword /></Page>;
}
