import "server-only";
// What pages load on the server: only things that everyone may see.
import { headers } from "next/headers";
import { cache } from "react";
import type { EventDetail, FoundEvent, Page } from "@/lib/types";
import { callBackend, visitorOf } from "./backend";

/** null if the API does not answer. Shared results are up to 30 seconds old. */
export async function discover(query: Record<string, string>, { share = false } = {}) {
  try {
    const response = await callBackend(
      `/api/v1/discover/?${new URLSearchParams(query)}`,
      share ? { next: { revalidate: 30 } } : { cache: "no-store", visitor: visitorOf(await headers()) },
    );
    return response.ok ? ((await response.json()) as Page<FoundEvent>) : null;
  } catch {
    return null;
  }
}

/** null if there is no such event. Throws if the API does not answer. */
export const getEvent = cache(async (slug: string) => {
  if (!/^[\w-]+$/.test(slug)) return null;
  const response = await callBackend(`/api/v1/e/${slug}/`, {
    cache: "no-store",
    visitor: visitorOf(await headers()),
  });
  if (response.status === 404) return null;
  if (!response.ok) throw new Error(`The API answered ${response.status}`);
  return (await response.json()) as EventDetail;
});
