import type { Metadata } from "next";
import { Login } from "@/features/account/Login";
import { safeNext } from "@/lib/links";
import { Page } from "@/parts/Page";

export const metadata: Metadata = { title: "Log in" };

export default async function LoginPage({ searchParams }: PageProps<"/login">) {
  const { next } = await searchParams;
  return <Page form><Login next={safeNext(typeof next === "string" ? next : null)} /></Page>;
}
