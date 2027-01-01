import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import { currentTheme } from "@/parts/Page";
import "@generated/design/tokens.css";
import "@generated/design/components.css";
import "./base.css";

export const metadata: Metadata = {
  title: { default: "Mitnity: find an event, book it, go", template: "%s | Mitnity" },
  description: "Find events near you, or make your own. Tickets come by email, ready to scan at the door.",
};

export const viewport: Viewport = { themeColor: [{ color: "#0e0a1d" }] };

export default async function Layout({ children }: { children: ReactNode }) {
  return (
    <html lang="en" data-theme={await currentTheme()}>
      <body>{children}</body>
    </html>
  );
}
