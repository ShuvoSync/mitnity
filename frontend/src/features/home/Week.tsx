import { look } from "@/lib/categories";
import type { Day } from "@/lib/dates";

type Props = { days: Day[]; dots: Record<string, string[]>; chosen: Day | null; onChoose: (day: Day | null) => void };

/** The next seven days. One dot for each event, at most three. */
export function Week({ days, dots, chosen, onChoose }: Props) {
  return (
    <section className="m-card m-week" aria-label="This week">
      <div>
        <h2 className="m-card-big">This week</h2>
        <span className="m-dim">{days[0]?.monthYear}</span>
      </div>
      <div className="m-week__days">
        {days.map((day) => {
          const events = dots[day.key] ?? [];
          const pressed = chosen?.key === day.key;
          return (
            <button
              key={day.key}
              className={`m-day ${events.length ? "m-day--events" : ""}`}
              type="button"
              aria-pressed={pressed}
              aria-label={`${day.long}, ${events.length === 1 ? "1 event" : `${events.length || "no"} events`}`}
              onClick={() => onChoose(pressed ? null : day)}
            >
              {day.weekday}
              <strong>{day.day}</strong>
              <span className="m-day__dots">{events.slice(0, 3).map((type, i) => <i key={i} className={look(type).css} />)}</span>
            </button>
          );
        })}
      </div>
    </section>
  );
}
