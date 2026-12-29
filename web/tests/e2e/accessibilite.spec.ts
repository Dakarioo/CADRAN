import { AxeBuilder } from "@axe-core/playwright";
import type { Page } from "@playwright/test";
import {
  dataFile,
  errorsExpected,
  expect,
  interactive,
  test,
} from "./fixtures";

const PAGES = [
  "",
  "explorer",
  "montres/citizen-nj015081e",
  "montres/rolex-126610ln",
  "marche",
  "comparer",
  "comparer?refs=citizen-nj015081e,seiko-srpd55,rolex-126610ln",
  "methodologie",
  "mentions-legales",
];
const violations = async (page: Page) => {
  const { violations: found } = await new AxeBuilder({ page })
    .withTags([
      "wcag2a",
      "wcag2aa",
      "wcag21a",
      "wcag21aa",
      "wcag22aa",
      "best-practice",
    ])
    .analyze();
  return found.map(
    (v) => `${v.id} : ${v.nodes.map((n) => n.target).join(" | ")}`,
  );
};
/** Width of what sticks out of the page. Tables scroll in their own frame. */
const overflow = (page: Page) =>
  page.evaluate(
    () =>
      document.documentElement.scrollWidth -
      document.documentElement.clientWidth,
  );

for (const path of PAGES)
  test(`axe, ordinateur et téléphone : /${path}`, async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto(path);
    await interactive(page);
    expect(await violations(page)).toEqual([]);
    await page.setViewportSize({ width: 360, height: 800 });
    expect(await violations(page)).toEqual([]);
  });

test(
  "axe : recherche ouverte, page inconnue, erreur",
  errorsExpected,
  async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    await page.goto("");
    await interactive(page);
    await page.keyboard.press("/");
    await page.getByRole("dialog").getByRole("combobox").fill("citizen");
    await expect(page.getByRole("option").first()).toBeVisible();
    expect(await violations(page)).toEqual([]);
    await page.goto("ailleurs");
    await interactive(page);
    expect(await violations(page)).toEqual([]);
    await page.route(dataFile("catalogue"), (route) => route.abort());
    await page.goto("explorer");
    await expect(page.getByRole("alert")).toBeVisible();
    expect(await violations(page)).toEqual([]);
  },
);

for (const width of [320, 360, 390, 768, 1024, 1440])
  test(`rien ne dépasse à ${width} px`, async ({ page }) => {
    await page.setViewportSize({ width, height: 900 });
    for (const path of PAGES) {
      await page.goto(path);
      await interactive(page);
      expect(await overflow(page), path).toBe(0);
    }
  });

test("texte espacé (WCAG 1.4.12) : rien n’est coupé", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of PAGES) {
    await page.goto(path);
    await interactive(page);
    // Through the DOM: the security policy of the page refuses an added style sheet.
    await page.evaluate(() => {
      for (const e of document.querySelectorAll<HTMLElement>(
        "main *, header *, footer *",
      )) {
        e.style.setProperty("line-height", "1.5", "important");
        e.style.setProperty("letter-spacing", "0.12em", "important");
        e.style.setProperty("word-spacing", "0.16em", "important");
      }
    });
    expect(await overflow(page), path).toBe(0);
  }
});

test("clavier : lien d’évitement, ordre, repère visible", async ({ page }) => {
  await page.goto("explorer");
  await interactive(page);
  await page.keyboard.press("Tab");
  const skip = page.getByRole("link", { name: "Aller au contenu" });
  await expect(skip).toBeFocused();
  await expect(skip).toBeInViewport();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await expect(
    page.getByRole("searchbox", { name: "Rechercher" }),
  ).toBeFocused();
  // Every stop is visible, outlined, and not hidden by another element.
  for (let i = 0; i < 24; i++) {
    const stop = await page.evaluate(() => {
      const e = document.activeElement as HTMLElement;
      const box = e.getBoundingClientRect();
      const style = getComputedStyle(e);
      const after = getComputedStyle(e, "::after");
      return {
        name: e.textContent || e.id,
        shown: box.width > 0 && box.bottom > 0 && box.top < innerHeight,
        outlined: [style, after].some(
          (s) =>
            s.outlineStyle !== "none" && Number.parseFloat(s.outlineWidth) >= 2,
        ),
      };
    });
    expect(stop, `arrêt ${i}`).toMatchObject({ shown: true, outlined: true });
    await page.keyboard.press("Tab");
  }
});

test("clavier : la barre du comparateur ne cache pas l’élément visé", async ({
  page,
}) => {
  await page.setViewportSize({ width: 390, height: 700 });
  await page.goto("explorer?marque=Citizen");
  await interactive(page);
  await page
    .getByRole("button", { name: /^Comparer / })
    .first()
    .click();
  await expect(page.locator(".tray")).toBeVisible();
  for (let i = 0; i < 16; i++) {
    await page.keyboard.press("Tab");
    const hidden = () =>
      page.evaluate(() => {
        const e = document.activeElement!;
        const tray = document.querySelector(".tray")!;
        if (tray.contains(e)) return false;
        return (
          e.getBoundingClientRect().top >= tray.getBoundingClientRect().top
        );
      });
    // WebKit scrolls to the focused element a few milliseconds after the key.
    await expect
      .poll(hidden, { message: `arrêt ${i}`, timeout: 1000 })
      .toBe(false);
  }
});

test("clavier : le dialogue garde puis rend la main", async ({ page }) => {
  await page.goto("");
  await interactive(page);
  const button = page.getByRole("button", { name: "Rechercher une montre" });
  await button.focus();
  await page.keyboard.press("Enter");
  await expect(page.getByRole("dialog").getByRole("combobox")).toBeFocused();
  for (let i = 0; i < 12; i++) {
    await page.keyboard.press("Tab");
    expect(
      await page.evaluate(
        () =>
          document.activeElement === document.body ||
          Boolean(document.activeElement!.closest("dialog")),
      ),
    ).toBe(true);
  }
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await expect(button).toBeFocused();
});

test("les cibles tactiles font au moins 24 px", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  for (const path of PAGES) {
    await page.goto(path);
    await interactive(page);
    const small = await page.evaluate(() =>
      [
        ...document.querySelectorAll<HTMLElement>(
          "button, select, input, nav a, .textlink, .primary",
        ),
      ]
        .filter((e) => e.offsetParent && !e.closest(".sr"))
        .map((e) => ({
          name: e.textContent,
          box: (e.closest("label.check") ?? e).getBoundingClientRect(),
        }))
        .filter(({ box }) => box.height < 24 || box.width < 24)
        .map(({ name, box }) => `${name} ${box.width}×${box.height}`),
    );
    expect(small, path).toEqual([]);
  }
});

test("mouvement réduit : aucune animation", async ({ page }) => {
  await page.emulateMedia({ reducedMotion: "reduce" });
  await page.goto("");
  await interactive(page);
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
  await page.getByRole("link", { name: "Voir le marché" }).click();
  await expect(page.locator("main h1")).toContainText("marché");
  expect(await page.evaluate(() => document.getAnimations().length)).toBe(0);
});
