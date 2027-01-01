"use client";
import Link from "next/link";
import { api, useAction, useApi } from "@/lib/api";
import type { User } from "@/lib/types";
import { Icon } from "@/parts/Icon";
import { LoadState } from "@/parts/Messages";
import { ChangeContact } from "./ChangeContact";
import { ChangePassword } from "./ChangePassword";
import { DeleteAccount } from "./DeleteAccount";
import { Notifications } from "./Notifications";
import { Profile } from "./Profile";

export function Account() {
  const { data: user, error, reload } = useApi<User>("user-details");
  const leave = useAction();
  if (!user) return <LoadState error={error} reload={reload} />;
  return (
    <>
      <div className="m-row">
        <h1 className="m-title">Account</h1>
        <button
          className="m-btn m-btn--soft m-push" type="button" disabled={leave.busy}
          onClick={() => leave.run(async () => {
            await api("logout", { method: "POST" }).catch(() => null); // the cookies are gone either way
            window.location.assign("/");
          })}
        >
          Log out
        </button>
      </div>
      <div className="m-row">
        <Link className="m-btn m-btn--soft" href="/organizer"><Icon name="calendar" />My events</Link>
        <Link className="m-btn m-btn--soft" href="/my-tickets"><Icon name="ticket" />My tickets</Link>
      </div>
      <Profile user={user} onSaved={reload} />
      <section className="m-card">
        <h2 className="m-card-title">Email and phone</h2>
        <div className="m-rows">
          <ChangeContact kind="email" current={user.email} onSaved={reload} />
          <ChangeContact kind="phone" current={user.phone} onSaved={reload} />
        </div>
      </section>
      {user.profile && <Notifications saved={user.profile.notification_prefs} />}
      <ChangePassword />
      <DeleteAccount />
    </>
  );
}
