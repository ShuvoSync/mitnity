// "Backend for the frontend": passes requests of our own pages to the API and adds
// the login from the cookies. /bff/events becomes /api/v1/events/.
import { NextResponse, type NextRequest } from "next/server";
import { callBackend, visitorOf } from "@/server/backend";
import { ACCESS, REFRESH, expiry, forgetLogin, refresh, saveLogin, type Tokens } from "@/server/session";

const MAX_BODY = 10 * 1024 * 1024; // the same limit as in docker/Caddyfile
const GIVES_LOGIN = new Set(["login", "auth/account-verify"]);
const ENDS_LOGIN = new Set(["logout", "change-password", "account/delete", "auth/reset-password/confirm"]);
const PASS_ON = ["content-type", "content-disposition", "x-request-id", "retry-after"];

const refuse = (status: number, detail: string) => NextResponse.json({ detail }, { status });

/** Another website must not be able to press buttons here in your name. */
function fromOurOwnPage(request: NextRequest) {
  const origin = request.headers.get("origin");
  const host = request.headers.get("x-forwarded-host") ?? request.headers.get("host");
  try {
    return origin !== null && new URL(origin).host === host;
  } catch {
    return false;
  }
}

async function handle(request: NextRequest, { params }: { params: Promise<{ path: string[] }> }) {
  const parts = (await params).path;
  const path = parts.join("/");
  if (!parts.every((part) => /^[\w-]+$/.test(part)) || parts[0] === "token" || parts[0] === "payments") {
    return refuse(404, "Not found.");
  }
  const reading = request.method === "GET";
  if (!reading && !fromOurOwnPage(request)) return refuse(403, "This request did not come from Mitnity.");
  if (Number(request.headers.get("content-length") ?? 0) > MAX_BODY) return refuse(413, "This is too large. The limit is 10 MB.");
  let body = reading ? undefined : await request.arrayBuffer();
  if (body && body.byteLength > MAX_BODY) return refuse(413, "This is too large. The limit is 10 MB.");

  // Who is asking?
  const refreshToken = request.cookies.get(REFRESH)?.value;
  let access = request.cookies.get(ACCESS)?.value;
  let renewed: Tokens | null = null;
  let ended = false;
  const renew = async () => {
    access = undefined;
    if (!refreshToken) return;
    const result = await refresh(refreshToken);
    if (result === "ended") ended = true;
    else if (result !== "unavailable") {
      renewed = result;
      access = result.access;
    }
  };
  if (path === "login") access = undefined;
  else if (!access || expiry(access) < Date.now() / 1000 + 20) await renew();

  const send = () => {
    const headers = new Headers();
    const type = request.headers.get("content-type");
    if (type) headers.set("Content-Type", type);
    headers.set("User-Agent", request.headers.get("user-agent") ?? "");
    if (access) headers.set("Authorization", `Bearer ${access}`);
    if (path === "logout") {
      headers.set("Content-Type", "application/json");
      body = new TextEncoder().encode(JSON.stringify({ refresh: renewed?.refresh ?? refreshToken ?? "" })).buffer;
    }
    return callBackend(`/api/v1/${path}/${request.nextUrl.search}`, {
      method: request.method, headers, body, cache: "no-store", visitor: visitorOf(request.headers),
    });
  };

  let answer: Response;
  try {
    answer = await send();
    if (answer.status === 401 && access && !renewed) {
      await renew(); // for example after the password was changed on another device
      answer = await send();
    }
  } catch {
    return refuse(502, "Mitnity does not answer right now.");
  }

  let content: BodyInit | null = answer.status === 204 ? null : await answer.arrayBuffer();
  let login: Tokens | null = renewed;
  if (answer.ok && GIVES_LOGIN.has(path)) {
    // The tokens go into cookies and are taken out of what the page can read.
    const { access: a, refresh: r, token, ...rest } = JSON.parse(new TextDecoder().decode(content as ArrayBuffer));
    login = token ?? (a && r ? { access: a, refresh: r } : null);
    content = JSON.stringify(rest);
  }
  const response = new NextResponse(content, { status: answer.status });
  for (const name of PASS_ON) {
    const value = answer.headers.get(name);
    if (value) response.headers.set(name, value);
  }
  response.headers.set("Cache-Control", "no-store");
  if (path === "logout" || ended || (answer.ok && ENDS_LOGIN.has(path))) forgetLogin(response);
  else if (login) saveLogin(request, response, login);
  return response;
}

export { handle as GET, handle as POST, handle as PUT, handle as PATCH, handle as DELETE };
