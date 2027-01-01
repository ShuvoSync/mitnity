// Pictures that people uploaded. On the live server Caddy answers these itself.
import { callBackend } from "@/server/backend";

export async function GET(_: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const parts = (await params).path;
  if (!parts.every((part) => /^[\w-]+(\.\w+)?$/.test(part))) return new Response(null, { status: 404 });
  const answer = await callBackend(`/media/${parts.join("/")}`).catch(() => null);
  if (!answer?.ok) return new Response(null, { status: 404 });
  return new Response(answer.body, {
    headers: {
      "Content-Type": answer.headers.get("content-type") ?? "application/octet-stream",
      "Cache-Control": "public, max-age=3600",
      // Never run an uploaded file as anything else
      "Content-Security-Policy": "default-src 'none'; sandbox",
    },
  });
}
