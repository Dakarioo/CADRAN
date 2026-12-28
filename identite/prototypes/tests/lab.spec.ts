import { test, expect } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { colors, paths, names, tokens } from "../src/model";

function luminance(c: string) {
  const [r, g, b] = c
    .slice(1)
    .match(/../g)!
    .map((hex) => parseInt(hex, 16) / 255)
    .map((v) => (v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4));
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}
for (const [d, name] of names.entries()) {
  test(name + " · contrastes", () => {
    const ratios = [];
    for (const bg of colors[d].slice(0, 2))
      for (const i of [2, 3, 5, 6, 7, 8, 9, 10]) {
        const a = luminance(bg),
          b = luminance(colors[d][i]);
        const ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
        expect(ratio, tokens[i] + " sur " + bg).toBeGreaterThanOrEqual(4.5);
        ratios.push(ratio);
      }
    console.log(name, "minimum", Math.min(...ratios).toFixed(2));
  });
  test(name + " · parcours", async ({ page }) => {
    const errors: string[] = [];
    page.on("pageerror", (e) => errors.push(e.message));
    page.on("console", (m) => {
      if (m.type() === "error") errors.push(m.text());
    });
    await page.goto("/#" + d + "/accueil");
    const button = (name: string) =>
      page.getByRole("button", { name, exact: true });
    await expect(page.locator("main h1")).toBeVisible();
    await page.keyboard.press("Tab");
    await expect(page.locator(".skip")).toBeFocused();
    if (d !== 1) {
      await button("Agrandir l’illustration").click();
      await expect(page.getByRole("dialog")).toBeVisible();
      await page.keyboard.press("Escape");
    }
    await page.keyboard.press("/");
    const query = page.getByRole("searchbox");
    await expect(query).toBeFocused();
    await query.fill("NJ0150 81e");
    await expect(page.locator(".card")).toHaveCount(1);
    await page.locator(".card").click();
    await expect(page.locator(".prices")).toContainText("223,80");
    await expect(page.locator(".prices")).toContainText("299");
    await page
      .locator(".switch button")
      .nth((d + 1) % 3)
      .click();
    await expect(page.locator("h1")).toHaveText("Tsuyosa");
    await button("Catalogue").click();
    await expect(query).toHaveValue("NJ0150 81e");
    await query.fill("zzzz");
    await expect(page.locator(".empty")).toBeVisible();
    await button("Voir tout le catalogue").click();
    await button("Page suivante").click();
    await expect(page.locator(".pagination")).toContainText("Page 2");
    await page.locator("select").first().selectOption("Rolex");
    await page.locator("select").last().selectOption("empty");
    await expect(page.locator("#count")).toContainText("14 références");
    await page.locator(".card").first().click();
    await expect(page.locator(".prices")).toContainText("Donnée indisponible");
    await button("Analyse").click();
    await expect(page.locator(".track")).toHaveCount(9);
    await button("Affiché · neuf").click();
    await expect(page.locator(".analysisGrid")).toContainText("111,30");
    await button("Ventes d’exception").click();
    await expect(page.locator("main")).toContainText("250 000 USD");
    await page.locator("select").selectOption("sold");
    await expect(page.locator("main")).toContainText("Effectif inférieur");
    await button("Écarts sur le neuf").click();
    await expect(page.locator("tbody tr")).toHaveCount(11);
    await button("Méthodologie").click();
    await expect(page.locator("main")).toContainText("CC BY 4.0");
    await button("Composants").click();
    await button("Erreur").click();
    await expect(page.locator(".bad")).toBeVisible();
    await button("Comparer").click();
    await expect(page.locator("iframe")).toHaveCount(3);
    await button("Fiche").click();
    await expect(page.frameLocator("iframe").first().locator("h1")).toHaveText(
      "Air-King",
    );
    await page.locator(".open").nth(d).click();
    await expect(page.locator("h1")).toHaveText("Air-King");
    await page.goBack();
    await expect(page.locator(".comparison")).toBeVisible();
    expect(errors).toEqual([]);
  });
  test(name + " · formats et mouvement réduit", async ({ page }) => {
    await page.emulateMedia({ reducedMotion: "reduce" });
    for (const w of [320, 390, 768, 820, 1024, 1440]) {
      await page.setViewportSize({ width: w, height: 880 });
      for (const path of paths) {
        await page.goto("/#" + d + "/" + path);
        await expect(page.locator("main")).toBeVisible();
        await expect(page).toHaveTitle(
          new RegExp(
            "CADRAN · " +
              [
                "Accueil",
                "Explorer",
                "Analyse",
                "Méthodologie",
                "Fiche",
                "Composants",
                "Comparer",
              ][paths.indexOf(path)],
          ),
        );
        const result = await page.evaluate(async () => {
          await document.fonts.ready;
          return {
            width: document.documentElement.scrollWidth,
            motion: document.getAnimations().length,
          };
        });
        expect.soft(result, path + " " + w).toEqual({ width: w, motion: 0 });
      }
    }
  });
  test(name + " · audit axe", async ({ page }) => {
    for (const path of paths.slice(0, d === 0 ? 7 : 6)) {
      await page.goto("/#" + d + "/" + path);
      await expect(page.locator("main")).toBeVisible();
      await expect(page).toHaveTitle(
        new RegExp(
          "CADRAN · " +
            [
              "Accueil",
              "Explorer",
              "Analyse",
              "Méthodologie",
              "Fiche",
              "Composants",
              "Comparer",
            ][paths.indexOf(path)],
        ),
      );
      await page.evaluate(() => document.fonts.ready);
      const { violations } = await new AxeBuilder({ page })
        .withTags(["wcag2a", "wcag2aa", "wcag21a", "wcag21aa"])
        .analyze();
      expect
        .soft(
          violations.map((v) => [
            v.id,
            v.nodes[0].target,
            v.nodes[0].failureSummary,
          ]),
          path,
        )
        .toEqual([]);
    }
  });
}
