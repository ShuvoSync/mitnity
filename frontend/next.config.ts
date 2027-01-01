// Settings of Next.js. Security headers that differ per request are in src/proxy.ts.
import path from "node:path";
import type { NextConfig } from "next";

const config: NextConfig = {
  output: "standalone", // a small folder with only what the live server needs
  outputFileTracingRoot: path.resolve(),
  turbopack: { root: path.resolve() },
  poweredByHeader: false,
  reactStrictMode: true,
  async headers() {
    return [
      {
        source: "/:path*",
        headers: [
          { key: "X-Content-Type-Options", value: "nosniff" },
          { key: "X-Frame-Options", value: "DENY" },
          { key: "Referrer-Policy", value: "strict-origin-when-cross-origin" },
          { key: "Permissions-Policy", value: "camera=(self), microphone=(), geolocation=()" },
        ],
      },
      // The address of these pages is a secret: never tell other sites, never index.
      ...["/orders/:path*", "/tickets/:path*"].map((source) => ({
        source,
        headers: [
          { key: "Referrer-Policy", value: "same-origin" },
          { key: "X-Robots-Tag", value: "noindex" },
        ],
      })),
    ];
  },
};

export default config;
