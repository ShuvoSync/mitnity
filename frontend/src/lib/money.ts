/** AED 80, or AED 80.50. Nothing to pay is "Free". */
export function price(amount: string | number | null, currency: string): string {
  return Number(amount ?? 0) > 0 ? money(amount, currency) : "Free";
}

export function money(amount: string | number | null, currency: string): string {
  const cents = Math.round(Number(amount ?? 0) * 100);
  const whole = Math.trunc(cents / 100).toString().replace(/\B(?=(\d{3})+$)/g, ",");
  const rest = Math.abs(cents % 100);
  return `${currency} ${whole}${rest ? `.${String(rest).padStart(2, "0")}` : ""}`.trim();
}
