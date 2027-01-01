"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Icon, type IconName } from "./Icon";

const PLACES: { href: string; name: string; icon: IconName; also?: string[] }[] = [
  { href: "/", name: "Events", icon: "home", also: ["/search", "/e/"] },
  { href: "/my-tickets", name: "Tickets", icon: "ticket", also: ["/orders/", "/tickets/"] },
  { href: "/organizer", name: "My events", icon: "calendar", also: ["/organizer/", "/door/"] },
  { href: "/account", name: "Account", icon: "account", also: ["/login", "/signup", "/forgot"] },
];

/** Phones only. */
export function BottomMenu() {
  const path = usePathname();
  return (
    <nav className="m-nav" aria-label="Main">
      {PLACES.map(({ href, name, icon, also = [] }) => (
        <Link key={href} href={href} aria-current={path === href || also.some((start) => path.startsWith(start)) ? "page" : undefined}>
          <Icon name={icon} />
          {name}
        </Link>
      ))}
    </nav>
  );
}
