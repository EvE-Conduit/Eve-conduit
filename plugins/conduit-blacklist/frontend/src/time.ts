// The expiry date's `<input type="datetime-local">` value. No React here, so it can be run on its own.

const pad = (n: number) => String(n).padStart(2, "0");

/**
 * ISO time -> the value a datetime-local input shows, in the browser's time zone on that date: a date on the other
 * side of a daylight saving change doesn't move by an hour each time the entry is saved.
 */
export function toLocal(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

/** The input's value -> ISO time, or null when it's empty. */
export function fromLocal(v: string): string | null {
  return v ? new Date(v).toISOString() : null;
}
