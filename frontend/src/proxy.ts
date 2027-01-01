// Runs before every page. It allows only our own scripts, and sends people who are
// not logged in to the login page. Real checks are in the API: this is only for comfort.
import { NextResponse, type NextRequest } from "next/server";

const NEEDS_LOGIN = /^\/(account|organizer|door)(\/|$)/;

export function proxy(request: NextRequest) {
  const { pathname, search } = request.nextUrl;
  if (NEEDS_LOGIN.test(pathname) && !request.cookies.has("mitnity_refresh")) {
    const login = request.nextUrl.clone();
    login.pathname = "/login";
    login.search = `?next=${encodeURIComponent(pathname + search)}`;
    return NextResponse.redirect(login);
  }

  const nonce = Buffer.from(crypto.randomUUID()).toString("base64");
  const developing = process.env.NODE_ENV === "development";
  const rules = [
    "default-src 'self'",
    `script-src 'self' 'nonce-${nonce}' 'strict-dynamic'${developing ? " 'unsafe-eval'" : ""}`,
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' blob: data:",
    `connect-src 'self'${developing ? " ws:" : ""}`,
    "object-src 'none'",
    "base-uri 'self'",
    "form-action 'self'",
    "frame-ancestors 'none'",
  ].join("; ");
  const headers = new Headers(request.headers);
  headers.set("Content-Security-Policy", rules); // Next.js reads the nonce from here
  const response = NextResponse.next({ request: { headers } });
  response.headers.set("Content-Security-Policy", rules);
  return response;
}

export const config = {
  matcher: ["/((?!bff|media|pictures|_next/static|_next/image|icon.svg|robots.txt).*)"],
};
