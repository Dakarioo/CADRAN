import { CalendarDays } from "lucide-react";
import { date } from "../utils/format";

/** Monogram of L'Observatoire, unchanged since Phase 04A (identite/directions/02/monogramme.svg). */
export function Mark() {
  return (
    <svg
      className="mark"
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      aria-hidden="true"
    >
      <g strokeWidth="2">
        <path strokeWidth="3" d="M42 13a21 21 0 1 0 0 22" />
        <path d="M4 17h34M4 31h34M3 24h43M24 3v42M24 3c-15 7-15 35 0 42M24 3c15 7 15 35 0 42" />
      </g>
    </svg>
  );
}

export function Logo() {
  return (
    <span className="logo">
      <Mark />
      CADRAN
    </span>
  );
}

export function Stamp({ day }: { day: string }) {
  return (
    <span className="stamp">
      <CalendarDays size={15} aria-hidden="true" />
      <span>
        Relevé du <time dateTime={day}>{date(day)}</time>
      </span>
    </span>
  );
}
