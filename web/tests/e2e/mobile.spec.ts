import { expect, interactive, test } from "./fixtures";

test("9. menu mobile", async ({ page }) => {
  await page.goto("");
  await interactive(page);
  const button = page.getByRole("button", { name: "Menu" });
  const menu = page.getByRole("navigation", { name: "Navigation principale" });
  await expect(menu).toBeHidden();
  await button.tap();
  await expect(button).toHaveAttribute("aria-expanded", "true");
  await expect(menu.getByRole("link")).toHaveCount(5);
  await page.keyboard.press("Escape");
  await expect(menu).toBeHidden();
  await expect(button).toBeFocused();
  await button.tap();
  await menu.getByRole("link", { name: "Marché" }).tap();
  await expect(page).toHaveURL(/\/marche$/);
  await expect(menu).toBeHidden();
});

test("les résultats passent avant les filtres", async ({ page }) => {
  await page.goto("explorer");
  await interactive(page);
  await expect(page.locator(".card").first()).toBeInViewport();
  await page.getByRole("button", { name: "Filtres et tri" }).tap();
  await page.getByRole("combobox", { name: "Marque" }).selectOption("Seiko");
  await expect(
    page.getByRole("button", { name: "Filtres et tri (1)" }),
  ).toBeVisible();
  await expect(page).toHaveURL(/marque=Seiko$/);
});

test("chercher et comparer au doigt", async ({ page }) => {
  await page.goto("explorer");
  await interactive(page);
  const buttons = page.getByRole("button", { name: /^Comparer / });
  await buttons.nth(0).tap();
  await buttons.nth(1).tap();
  await page
    .getByRole("complementary", { name: "Sélection du comparateur" })
    .getByRole("link", { name: "Comparer" })
    .tap();
  await expect(page.getByRole("table")).toBeVisible();
  await page.getByRole("button", { name: "Rechercher une montre" }).tap();
  await page.getByRole("dialog").getByRole("combobox").fill("rolex");
  await page.getByRole("option").first().tap();
  await expect(page).toHaveURL(/\/montres\/rolex/);
});
