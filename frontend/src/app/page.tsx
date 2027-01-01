// Home: search, this week, event types, coming up.
import { connection } from "next/server";
import { Home } from "@/features/home/Home";
import { HOME_TYPES } from "@/lib/categories";
import { dayKey, weekFrom } from "@/lib/dates";
import { BottomMenu } from "@/parts/BottomMenu";
import { TopBar } from "@/parts/Page";
import { discover } from "@/server/public";

export default async function HomePage() {
  await connection(); // made for every visit, not once while building
  const zone = process.env.SITE_TIMEZONE || "Asia/Dubai";
  const days = weekFrom(new Date(), zone);
  const [coming, week, ...types] = await Promise.all([
    discover({}, { share: true }),
    discover({ starts_after: days[0]!.starts, starts_before: days[6]!.ends }, { share: true }),
    ...HOME_TYPES.map((category) => discover({ category }, { share: true })),
  ]);
  const dots: Record<string, string[]> = {};
  for (const event of week?.results ?? []) {
    (dots[dayKey(event.starts_at, zone)] ??= []).push(event.category);
  }
  return (
    <Home
      bar={<TopBar home />}
      menu={<BottomMenu />}
      days={days}
      dots={dots}
      counts={HOME_TYPES.map((category, i) => ({ category, count: types[i]?.count ?? null }))}
      coming={coming}
    />
  );
}
