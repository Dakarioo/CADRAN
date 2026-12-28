// Written by hand rather than with toLocaleString: the prerendered page and the browser must produce the
// same characters, and the thousands separator changes from one engine to another.
const THIN = "\u202f";
const FIXED = "\u00a0";

const MONTHS = [
  "janvier",
  "février",
  "mars",
  "avril",
  "mai",
  "juin",
  "juillet",
  "août",
  "septembre",
  "octobre",
  "novembre",
  "décembre",
];
const SHORT_MONTHS = [
  "janv.",
  "févr.",
  "mars",
  "avr.",
  "mai",
  "juin",
  "juil.",
  "août",
  "sept.",
  "oct.",
  "nov.",
  "déc.",
];

/** French number, with at most `decimals` digits after the comma. Trailing zeros are dropped. */
export function number(value: number, decimals = 2): string {
  // Half up on the decimal value: in binary, 25.15 is slightly below itself and would give 25,1.
  const scale = 10 ** decimals;
  const digits = Number((Math.abs(value) * scale).toPrecision(14));
  const [whole = "0", fraction = ""] = (Math.round(digits) / scale)
    .toFixed(decimals)
    .split(".");
  const grouped = whole.replace(/\B(?=(\d{3})+$)/g, THIN);
  const kept = fraction.replace(/0+$/, "");
  const text = kept ? `${grouped},${kept}` : grouped;
  return value < 0 && /[1-9]/.test(text) ? `\u2212${text}` : text;
}

/** Cents are shown when there are some: 299 €, 223,80 €. From 10 000 €, they would only be the trace of a conversion. */
export function euros(value: number | null): string {
  if (value === null) return "Donnée indisponible";
  const cents = value < 10_000 && Math.round(value * 100) % 100 !== 0;
  const text = number(value, cents ? 2 : 0);
  return `${cents && /,\d$/.test(text) ? `${text}0` : text}${FIXED}€`;
}

/** Axis label: full below a million, then in millions. */
export function axisEuros(value: number, max: number): string {
  return max >= 1_000_000
    ? `${number(value / 1_000_000)}${FIXED}M`
    : number(value);
}

/** Ratio to percentage: 0.05 gives « 5 % ». */
export function percent(
  ratio: number,
  { decimals = 1, signed = false } = {},
): string {
  const text = number(ratio * 100, decimals);
  return `${signed && ratio > 0 ? "+" : ""}${text}${FIXED}%`;
}

function parts(day: string): [number, number, number] {
  const [year = 0, month = 1, dayOfMonth = 1] = day
    .slice(0, 10)
    .split("-")
    .map(Number);
  return [year, month, dayOfMonth];
}
const ordinal = (day: number) => (day === 1 ? "1er" : String(day));

export function date(day: string): string {
  const [year, month, dayOfMonth] = parts(day);
  return `${ordinal(dayOfMonth)} ${MONTHS[month - 1]} ${year}`;
}
export function shortDate(day: string): string {
  const [year, month, dayOfMonth] = parts(day);
  return `${ordinal(dayOfMonth)} ${SHORT_MONTHS[month - 1]} ${year}`;
}

/** A moment, on the clock of Paris. */
export function dateTime(moment: string): string {
  const fields = Object.fromEntries(
    new Intl.DateTimeFormat("en-GB", {
      timeZone: "Europe/Paris",
      year: "numeric",
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hourCycle: "h23",
    })
      .formatToParts(new Date(moment))
      .map(({ type, value }) => [type, value]),
  );
  return `${date(`${fields.year}-${fields.month}-${fields.day}`)} à ${fields.hour}${FIXED}h${FIXED}${fields.minute}`;
}

const DAY = 86_400_000;
export function daysBetween(from: string, to: string): number {
  return Math.round(
    (Date.parse(to.slice(0, 10)) - Date.parse(from.slice(0, 10))) / DAY,
  );
}

export function plural(count: number, one: string, many = `${one}s`): string {
  return `${number(count)} ${Math.abs(count) < 2 ? one : many}`;
}
