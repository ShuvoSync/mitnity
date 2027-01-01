import Link from "next/link";
import { Empty } from "@/parts/Messages";
import { Page } from "@/parts/Page";

export default function NotFound() {
  return (
    <Page>
      <Empty title="This page does not exist" text="The link may be wrong, or the event is not published yet.">
        <Link className="m-btn" href="/">Find an event</Link>
      </Empty>
    </Page>
  );
}
