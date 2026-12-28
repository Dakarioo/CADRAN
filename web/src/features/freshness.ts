import { daysBetween } from "../utils/format";

/** The survey is daily: beyond three days, a run is missing and the reader is told. */
export const STALE_AFTER_DAYS = 3;

export const ageInDays = (day: string, today: string) =>
  daysBetween(day, today);
export const isStale = (day: string, today: string) =>
  ageInDays(day, today) > STALE_AFTER_DAYS;
