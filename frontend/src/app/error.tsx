"use client";
import { Empty } from "@/parts/Messages";

/** Shown when a page could not be made, for example when the API is not running. */
export default function ErrorPage({ error, reset }: { error: Error & { digest?: string }; reset: () => void }) {
  return (
    <div className="m-page m-page--quiet m-fill">
      <main className="m-wrap m-main">
        <Empty title="This page could not load" text="Mitnity does not answer right now. Try again in a moment.">
          <button className="m-btn" type="button" onClick={reset}>Try again</button>
          {error.digest && <span className="m-small m-dim">Error number: {error.digest}</span>}
        </Empty>
      </main>
    </div>
  );
}
