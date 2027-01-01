import type { MetadataRoute } from "next";

export default function robots(): MetadataRoute.Robots {
  return {
    rules: { userAgent: "*", disallow: ["/orders/", "/tickets/", "/my-tickets", "/account", "/organizer", "/door/", "/bff/"] },
  };
}
