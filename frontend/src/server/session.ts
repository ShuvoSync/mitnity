import "server-only";
// The login of a person: two cookies that scripts in the page cannot read.
//   access    proves who you are, works for 30 minutes
//   refresh   gets a new pair, works for 7 days and only once
import type { NextRequest, NextResponse } from "next/server";
import { callBackend } from "./backend";

export const ACCESS = "mitnity_access";
export const REFRESH = "mitnity_refresh";

export type Tokens = { access: string; refresh: string };
/** "ended": log in again. "unavailable": the API did not answer, so keep the login. */
type Refreshed = Tokens | "ended" | "unavailable";

/** When a token stops working, in seconds. 0 if it cannot be read. */
export function expiry(token: string): number {
  try {
    const body = JSON.parse(Buffer.from(token.split(".")[1]!, "base64url").toString());
    return Number(body.exp) || 0;
  } catch {
    return 0;
  }
}

// A page often sends several requests at once. If each used the same refresh token,
// the first would win and the others would log the person out. So they share one answer.
// This works because there is one frontend server; with more, keep this in Redis.
const shared = new Map<string, Promise<Refreshed>>();
const SHARE_MS = 60_000;

export function refresh(token: string): Promise<Refreshed> {
  const running = shared.get(token);
  if (running) return running;
  const answer = askForTokens(token);
  shared.set(token, answer);
  void answer.then((result) => {
    if (result === "unavailable") shared.delete(token);
    else setTimeout(() => shared.delete(token), SHARE_MS).unref();
  });
  return answer;
}

async function askForTokens(token: string): Promise<Refreshed> {
  try {
    const response = await callBackend("/api/v1/token/refresh/", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ refresh: token }),
      cache: "no-store",
    });
    if (response.ok) return (await response.json()) as Tokens;
    return response.status === 401 || response.status === 400 ? "ended" : "unavailable";
  } catch {
    return "unavailable";
  }
}

export function saveLogin(request: NextRequest, response: NextResponse, tokens: Tokens) {
  const secure = (request.headers.get("x-forwarded-proto") ?? request.nextUrl.protocol).startsWith("https");
  for (const [name, value] of [[ACCESS, tokens.access], [REFRESH, tokens.refresh]] as const) {
    response.cookies.set(name, value, {
      httpOnly: true, sameSite: "lax", secure, path: "/", expires: new Date(expiry(value) * 1000),
    });
  }
}

export function forgetLogin(response: NextResponse) {
  response.cookies.delete(ACCESS);
  response.cookies.delete(REFRESH);
}
