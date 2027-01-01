// Turns every kind of error answer of the API into words for the person.

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status: number,
    /** The rule that was broken, for example "event_full". See exceptions.py. */
    readonly code: string | null = null,
    /** Errors that belong to one form field. */
    readonly fields: Record<string, string> = {},
    readonly body: unknown = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

const isObject = (value: unknown): value is Record<string, unknown> =>
  typeof value === "object" && value !== null && !Array.isArray(value);

/** The first sentence in lists and objects inside each other. */
function firstText(value: unknown): string {
  if (typeof value === "string") return value;
  if (Array.isArray(value)) return value.map(firstText).filter(Boolean).join(" ");
  if (isObject(value)) return firstText(Object.values(value));
  return "";
}

const GENERAL = new Set(["detail", "code", "non_field_errors", "request_id"]);

export function readError(status: number, body: unknown, retryAfter?: string | null): ApiError {
  const data = isObject(body) ? body : {};
  const code = typeof data.code === "string" ? data.code : null;
  if (status === 429 && code !== "rate_limited") {
    const wait = Number(retryAfter) > 0 ? `${retryAfter} seconds` : "a minute";
    return new ApiError(`Too many tries. Wait ${wait} and try again.`, status, code, {}, body);
  }
  if (status >= 500 && code !== "ticket_not_sent" && code !== "payment_unavailable" && !data.verification_id) {
    const id = typeof data.request_id === "string" ? ` Error number: ${data.request_id}.` : "";
    return new ApiError(`Something went wrong on our side. Try again in a moment.${id}`, status, code, {}, body);
  }
  const fields: Record<string, string> = {};
  for (const [name, value] of Object.entries(data)) {
    if (!GENERAL.has(name) && status === 400 && firstText(value)) fields[name] = firstText(value);
  }
  const message =
    firstText(data.detail) ||
    firstText(data.non_field_errors) ||
    (Array.isArray(body) ? firstText(body) : "") ||
    (Object.keys(fields).length ? "Check the marked fields." : "This did not work. Try again.");
  return new ApiError(message, status, code, fields, body);
}

export const NO_CONNECTION = "We cannot reach Mitnity. Check your internet and try again.";

export function messageOf(error: unknown): string {
  return error instanceof ApiError ? error.message : NO_CONNECTION;
}
