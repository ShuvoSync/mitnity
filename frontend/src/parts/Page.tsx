// The frame of every page: top bar, content, and the bottom menu on phones.
import Link from "next/link";
import { cookies } from "next/headers";
import type { ReactNode } from "react";
import { REFRESH } from "@/server/session";
import { BottomMenu } from "./BottomMenu";
import { Icon } from "./Icon";
import { SearchBar } from "./SearchBar";
import { ThemeButton, type Theme } from "./ThemeButton";

export async function currentTheme(): Promise<Theme> {
  return (await cookies()).get("mitnity-theme")?.value === "light" ? "light" : "dark";
}

/** Only for what the page looks like. The API checks every request by itself. */
export async function isLoggedIn() {
  return (await cookies()).has(REFRESH);
}

export async function TopBar({ search = "", home = false }: { search?: string; home?: boolean }) {
  const loggedIn = await isLoggedIn();
  return (
    <header className="m-bar">
      <div className="m-wrap">
        <Link className={`m-logo ${home ? "m-swap" : ""}`} href="/">Mitnity</Link>
        <SearchBar className="m-bar__mid" value={search} />
        <ThemeButton theme={await currentTheme()} />
        <Link className="m-link m-wide" href="/my-tickets">My tickets</Link>
        {loggedIn ? (
          <>
            <Link className="m-link m-wide" href="/organizer">My events</Link>
            <Link className="m-round m-wide" href="/account" aria-label="Account"><Icon name="account" /></Link>
          </>
        ) : (
          <Link className="m-link m-wide" href="/login">Log in</Link>
        )}
        <Link className="m-btn m-wide" href="/organizer/new"><Icon name="plus" />Create event</Link>
      </div>
    </header>
  );
}

type Props = {
  children: ReactNode;
  search?: string;
  /** What is fixed at the bottom on phones. Left out: the normal menu. null: nothing, so that
      the menu never covers a QR code. */
  bottom?: ReactNode;
  /** One card in the middle, 480px wide. */
  form?: boolean;
};

export function Page({ children, search, bottom = <BottomMenu />, form = false }: Props) {
  return (
    <div className="m-page m-page--quiet m-fill">
      <TopBar search={search} />
      <main className={`m-wrap m-main ${form ? "m-wrap--form" : ""}`}>{children}</main>
      {bottom}
    </div>
  );
}
