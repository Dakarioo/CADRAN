import { cleanup, configure } from "@testing-library/react";
import { afterEach, beforeEach, vi } from "vitest";
import { reset } from "../src/data/store";
import { select } from "../src/features/comparison";
import { serveData } from "./data";

// Long enough for a machine already busy with the browser tests.
configure({ asyncUtilTimeout: 5000 });

if (typeof document !== "undefined") {
  // Missing in jsdom.
  Element.prototype.scrollIntoView = () => undefined;
  window.scrollTo = () => undefined;
  HTMLDialogElement.prototype.showModal ??= function showModal(
    this: HTMLDialogElement,
  ) {
    this.open = true;
  };
  HTMLDialogElement.prototype.close ??= function close(
    this: HTMLDialogElement,
  ) {
    this.open = false;
  };
}
beforeEach(() => {
  serveData();
});
afterEach(() => {
  if (typeof document === "undefined") return;
  cleanup();
  reset();
  select([]);
  sessionStorage.clear();
  localStorage.clear();
  vi.useRealTimers();
});
