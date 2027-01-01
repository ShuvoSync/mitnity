import { look } from "@/lib/categories";
import type { Category } from "@/lib/types";
import { Picture } from "@/parts/Picture";

export type TypeCount = { category: Category; count: number | null };
type Props = { types: TypeCount[]; chosen: Category | null; onChoose: (type: Category | null) => void };

/** The tall tickets. To animate them later: move the picture, not the card. */
export function TypeTickets({ types, chosen, onChoose }: Props) {
  return (
    <div className="m-types">
      {types.map(({ category, count }) => {
        const { css, picture, short } = look(category);
        const pressed = chosen === category;
        return (
          <button key={category} className={`m-type ${css}`} type="button" aria-pressed={pressed} onClick={() => onChoose(pressed ? null : category)}>
            <span className="m-type__top"><Picture name={picture} /></span>
            <span className="m-type__tear" />
            <span className="m-type__text">
              <strong className="m-card-big">{short}</strong>
              <span>{count === null ? "See events" : count === 1 ? "1 event" : `${count} events`}</span>
            </span>
          </button>
        );
      })}
    </div>
  );
}
