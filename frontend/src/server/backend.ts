import "server-only";
// The only file that calls the Django API. In containers API_URL is the name of
// the backend container, so these calls never leave the computer.

const API_URL = (process.env.API_URL || "http://localhost:8000").replace(/\/+$/, "");
// Django only answers for the names in ALLOWED_HOSTS.
const firstHost = (process.env.API_HOST || "").split(",")[0]!.trim().replace(/^\./, "");
const API_HOST = !firstHost || firstHost === "*" ? "localhost" : firstHost;

/** The address of the visitor, as told by Caddy. Django counts requests per visitor. */
export const visitorOf = (headers: Headers) =>
  headers.get("x-forwarded-for")?.split(",").pop()?.trim() || null;

export function callBackend(
  path: string,
  { headers, visitor, ...init }: RequestInit & { visitor?: string | null; next?: { revalidate: number } } = {},
) {
  const all = new Headers(headers);
  all.set("Host", API_HOST);
  all.set("X-Forwarded-Proto", "https"); // otherwise Django redirects to HTTPS
  if (visitor) all.set("X-Forwarded-For", visitor);
  return fetch(API_URL + path, { redirect: "manual", signal: AbortSignal.timeout(30_000), ...init, headers: all });
}
