import type { Metadata } from "next";
import { SignUp } from "@/features/account/SignUp";
import { safeNext } from "@/lib/links";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Sign up" };

export default async function SignUpPage({ searchParams }: PageProps<"/signup">) {
  const { next } = await searchParams;
  return <Page form><SignUp next={safeNext(typeof next === "string" ? next : null)} /></Page>;
}
