import { test as base, expect, type Page } from "@playwright/test";
import type { Catalogue, Watch } from "../../src/types/site";

/** Every test fails on a console error, a broken file or a request to another site. */
export const test = base.extend<{ strict: void; catalogue: Watch[] }>({
  strict: [
    async ({ page, baseURL }, use, info) => {
      const problems: string[] = [];
      const allowed = info.annotations.some(
        (a) => a.type === "erreurs attendues",
      );
      page.on("console", (m) => {
        if (m.type() === "error" || m.type() === "warning")
          problems.push(`console : ${m.text()}`);
      });
      page.on("pageerror", (e) => problems.push(`exception : ${e.message}`));
      page.on("request", (r) => {
        if (!r.url().startsWith(new URL(baseURL!).origin))
          problems.push(`requête externe : ${r.url()}`);
      });
      await use();
      if (!allowed) expect(problems).toEqual([]);
    },
    { auto: true },
  ],
  /** The scenarios follow the survey online, whatever it is: no reference price is written in the tests. */
  catalogue: async ({ request }, use) => {
    const response = await request.get("data/catalogue.json");
    await use(((await response.json()) as Catalogue).watches);
  },
});
export const errorsExpected = {
  annotation: { type: "erreurs attendues" },
};
export { expect };

/** A file of the site, in the folder of a publication or at its public address. */
export const dataFile = (name: string) =>
  new RegExp(`/data/(releases/\\w+/)?${name}\\.json`);

export const flat = (text: string | null) =>
  (text ?? "").replace(/[\u00a0\u202f]/g, " ");
export const ready = (page: Page) =>
  expect(page.locator("main h1")).toBeVisible();
/** Hydrated: the page answers, it is not only the prerendered text. */
export const interactive = (page: Page) =>
  page.waitForFunction(() => document.documentElement.dataset.ready === "");
