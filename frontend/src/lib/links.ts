/** Only an address on this site, so that a link cannot send people elsewhere after login. */
export function safeNext(next: string | null | undefined): string {
  if (!next || !next.startsWith("/")) return "/";
  try {
    const url = new URL(next, "http://here.invalid");
    return url.host === "here.invalid" ? url.pathname + url.search : "/";
  } catch {
    return "/";
  }
}

/** Uploaded pictures are shown from this site: http://x/media/a.png -> /media/a.png */
export function mediaPath(address: string | null): string | null {
  if (!address) return null;
  try {
    const { pathname } = new URL(address, "http://here.invalid");
    return pathname.startsWith("/media/") ? pathname : null;
  } catch {
    return null;
  }
}

/** A link that someone typed. Anything but a web address is not shown as a link. */
export const webLink = (address: string | null | undefined) =>
  address && /^https?:\/\//i.test(address) ? address : null;

/** People type an email or a phone in one field; the API wants to know which. */
export const contact = (text: string) =>
  text.includes("@") ? { email: text.trim() } : { phone: text.trim() };
