type Props = { name: string; value: number; max: number; onChange: (value: number) => void };

/** Minus, number, plus. */
export function TicketCount({ name, value, max, onChange }: Props) {
  return (
    <div className="m-count">
      <button type="button" aria-label={`Fewer ${name}`} disabled={value <= 0} onClick={() => onChange(value - 1)}>&minus;</button>
      <output aria-label={`Number of ${name}`}>{value}</output>
      <button type="button" aria-label={`More ${name}`} disabled={value >= max} onClick={() => onChange(value + 1)}>+</button>
    </div>
  );
}
