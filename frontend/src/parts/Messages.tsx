import type { ReactNode } from "react";
import { Icon } from "./Icon";
import { Picture } from "./Picture";

type Kind = "ok" | "warn" | "bad";

/** A message in the page, above the thing it is about. */
export function Note({ kind, children }: { kind?: Kind; children: ReactNode }) {
  return (
    <div className={`m-note ${kind ? `m-${kind}` : ""}`} role={kind === "bad" ? "alert" : "status"}>
      <Icon name={kind === "ok" ? "check" : "alert"} />
      <div>{children}</div>
    </div>
  );
}

/** A short word about the state of something. Always words, never only a colour. */
export function Label({ kind, children }: { kind?: Kind; children: ReactNode }) {
  return <span className={`m-label ${kind ? `m-${kind}` : ""}`}>{kind === "ok" && <Icon name="check" />}{children}</span>;
}

/** Nothing here. Say what is missing, and give one thing to do. */
export function Empty({ picture = "ticket", title, text, children }: { picture?: string; title: string; text: string; children?: ReactNode }) {
  return (
    <section className="m-card m-empty">
      <Picture name={picture} lazy />
      <h2 className="m-card-title">{title}</h2>
      <p className="m-dim">{text}</p>
      {children}
    </section>
  );
}

export const Loading = ({ what = "Loading" }: { what?: string }) => (
  <div className="m-wait" role="status">{what}…</div>
);

/** Loading, or what went wrong with a way to try again. */
export function LoadState({ error, reload }: { error: string | null; reload: () => void }) {
  if (!error) return <Loading />;
  return (
    <>
      <Note kind="bad">{error}</Note>
      <div className="m-row"><button className="m-btn m-btn--soft" type="button" onClick={reload}>Try again</button></div>
    </>
  );
}
