import { errorsExpected, expect, flat, interactive, test } from "./fixtures";

test("1. ouvrir le site", async ({ page }) => {
  const response = await page.goto("");
  expect(response!.status()).toBe(200);
  await expect(page).toHaveTitle(/CADRAN/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText(
    "Observer",
  );
  await expect(page.locator(".bar .track i").first()).toBeVisible();
});

test("2. aller au catalogue", async ({ page, catalogue }) => {
  await page.goto("");
  await interactive(page);
  await page
    .getByRole("navigation", { name: "Navigation principale" })
    .getByRole("link", { name: "Explorer" })
    .click();
  await expect(page).toHaveURL(/\/explorer$/);
  await expect(page.locator("#count")).toContainText(String(catalogue.length));
  await expect(page.locator(".card")).toHaveCount(24);
});

test("3 et 4. rechercher une référence et ouvrir sa fiche", async ({
  page,
  catalogue,
}) => {
  const watch = catalogue.find((w) => w.prices.length)!;
  await page.goto("");
  await interactive(page);
  await page.keyboard.press("/");
  const dialog = page.getByRole("dialog", { name: "Rechercher une montre" });
  await dialog
    .getByRole("combobox")
    .fill(watch.reference.toLowerCase().replace(/[^a-z0-9]/g, " "));
  await expect(dialog.getByRole("option").first()).toBeVisible();
  await page.keyboard.press("ArrowDown");
  await page.keyboard.press("Enter");
  await expect(page).toHaveURL(new RegExp(`/montres/${watch.watch_id}$`));
  await expect(page.getByRole("heading", { level: 1 })).toHaveText(watch.model);
  await expect(page).toHaveTitle(new RegExp(watch.brand));
});

test("5. comparer deux montres", async ({ page, catalogue }) => {
  const [first, second] = catalogue.filter((w) =>
    w.prices.some((p) => p.price_type === "retail_list"),
  );
  await page.goto("explorer");
  await interactive(page);
  for (const { reference } of [first!, second!]) {
    await page.getByRole("searchbox", { name: "Rechercher" }).fill(reference);
    await page
      .getByRole("button", { name: new RegExp(`^Comparer .*${reference}`) })
      .click();
  }
  await page
    .getByRole("complementary", { name: "Sélection du comparateur" })
    .getByRole("link", { name: "Comparer" })
    .click();
  await expect(page).toHaveURL(
    new RegExp(`refs=${first!.watch_id},${second!.watch_id}$`),
  );
  const table = page.getByRole("table");
  await expect(table.getByRole("columnheader")).toHaveCount(3);
  await expect(table).toContainText("Prix conseillé");
  await expect(
    page.getByRole("heading", { name: "Lecture des prix" }),
  ).toBeVisible();
  // The address is enough to find the comparison again.
  await page.reload();
  await expect(page.getByRole("table").getByRole("columnheader")).toHaveCount(
    3,
  );
});

test("6. consulter les données de prix", async ({ page, catalogue }) => {
  const watch = catalogue.find((w) => w.prices.length === 2)!;
  await page.goto(`montres/${watch.watch_id}`);
  const prices = page.locator(".prices");
  for (const price of watch.prices) {
    await expect(prices).toContainText(
      new Intl.NumberFormat("fr-FR").format(Math.trunc(price.price_eur)),
    );
    if (price.url)
      await expect(prices.locator(`a[href="${price.url}"]`)).toBeVisible();
  }
  await page.goto("marche");
  await interactive(page);
  const tabs = page.getByRole("group", { name: "Source et nature du prix" });
  await tabs.getByRole("button", { name: /^Prix affiché/ }).click();
  await expect(page).toHaveURL(/perimetre=/);
  await expect(page.locator(".readout")).toContainText("Galerie des Montres");
  // A bar explains itself on hover, and its value is also in a table.
  await page.locator(".bar .track").first().hover();
  await expect(page.locator(".tip").first()).toBeVisible();
  await expect(
    page
      .getByRole("table", { name: /Prix en euros/ })
      .getByRole("row")
      .nth(1),
  ).toBeVisible();
});

test("7. atteindre les sources et télécharger un fichier", async ({
  page,
  request,
}) => {
  await page.goto("");
  await interactive(page);
  await page
    .getByRole("contentinfo")
    .getByRole("link", { name: "Télécharger les données" })
    .click();
  await expect(page).toHaveURL(/methodologie#donnees$/);
  await expect(page.locator("#donnees")).toBeInViewport();
  const link = page.getByRole("link", { name: "market_overview.json" });
  const file = await request.get((await link.getAttribute("href"))!);
  expect(file.status()).toBe(200);
  expect((await file.json()).data_origin).toBe("real");
  await expect(page.locator("#sources")).toContainText("CC BY 4.0");
  await expect(page.locator("#limites")).toContainText(
    "Ce que CADRAN ne mesure pas encore",
  );
});

test("8. recharger une page profonde", async ({ page, catalogue }) => {
  const { watch_id, model } = catalogue.at(-1)!;
  for (const path of [
    `montres/${watch_id}`,
    "marche",
    "methodologie#limites",
    "explorer?marque=Citizen&page=2",
  ]) {
    await page.goto(path);
    const before = flat(await page.locator("main h1").textContent());
    const response = await page.reload();
    // 304: the browser asked whether its copy was still valid.
    expect([200, 304]).toContain(response!.status());
    await interactive(page);
    expect(flat(await page.locator("main h1").textContent())).toBe(before);
  }
  await expect(page.getByText(/^Page 2 sur/)).toBeVisible();
  await page.goto(`montres/${watch_id}`);
  await expect(page.locator("main h1")).toHaveText(model);
});

test("10. données indisponibles", errorsExpected, async ({ page }) => {
  await page.route("**/data/catalogue.json*", (route) => route.abort());
  await page.goto("explorer");
  await expect(
    page.getByRole("heading", { name: "Relevé indisponible" }),
  ).toBeVisible();
  // The prerendered prices disappear: they could not be checked.
  expect(await page.locator("main").textContent()).not.toContain("€");
  await page.unroute("**/data/catalogue.json*");
  await page.getByRole("button", { name: "Réessayer" }).click();
  await expect(page.locator(".card").first()).toBeVisible();

  await page.route("**/data/exports/market_overview.json*", (route) =>
    route.fulfill({
      json: { data_origin: "synthetic", name: "market_overview" },
    }),
  );
  await page.goto("marche");
  await expect(
    page.getByRole("heading", { name: "Données refusées" }),
  ).toBeVisible();
});

test("pendant une mise en ligne, l’ancienne page prend les nouvelles données", async ({
  page,
}) => {
  await page.route("**/data/manifest.json*", async (route) => {
    const response = await route.fetch();
    const manifest = await response.json();
    await route.fulfill({
      response,
      json: {
        ...manifest,
        data_as_of: "2027-01-15",
        published_at: "2027-01-15T06:20:00.000Z",
      },
    });
  });
  await page.goto("");
  await interactive(page);
  await expect(
    page.locator("header").getByText("15 janvier 2027"),
  ).toBeVisible();
});

test(
  "une adresse inconnue répond 404 et propose un retour",
  errorsExpected,
  async ({ page }) => {
    const response = await page.goto("ailleurs/loin");
    expect(response!.status()).toBe(404);
    await expect(page.getByRole("heading", { level: 1 })).toContainText(
      "introuvable",
    );
    await page.locator("main").getByRole("link").first().click();
    await expect(page.locator("main h1")).not.toContainText("introuvable");
  },
);

test("le bouton retour rend la recherche et la position", async ({ page }) => {
  await page.goto("explorer?marque=Seiko");
  await interactive(page);
  await page.locator(".card").nth(10).getByRole("link").click();
  await expect(page).toHaveURL(/montres\/seiko/);
  await page.goBack();
  await expect(page).toHaveURL(/explorer\?marque=Seiko$/);
  await expect(page.locator(".card").nth(10)).toBeInViewport();
});

test("sans JavaScript, les textes et les chiffres se lisent", async ({
  browser,
  baseURL,
}) => {
  const context = await browser.newContext({
    javaScriptEnabled: false,
    baseURL,
  });
  const page = await context.newPage();
  await page.goto("marche");
  await expect(page.locator("main h1")).toBeVisible();
  await expect(page.getByRole("table").first()).toContainText("€");
  await page.goto("");
  await page.getByRole("link", { name: "Explorer les montres" }).click();
  await expect(page.locator(".card")).toHaveCount(24);
  await context.close();
});

test("aucun lien interne n’est rompu", async ({ page, request }) => {
  const found = new Set<string>();
  for (const path of [
    "",
    "explorer",
    "marche",
    "comparer",
    "methodologie",
    "mentions-legales",
  ]) {
    await page.goto(path);
    for (const href of await page
      .locator("a[href]")
      .evaluateAll((links) => links.map((a) => (a as HTMLAnchorElement).href)))
      if (new URL(href).origin === new URL(page.url()).origin)
        found.add(href.split("#")[0]!);
  }
  expect(found.size).toBeGreaterThan(40);
  const broken: string[] = [];
  await Promise.all(
    [...found].map(async (href) => {
      const { status } = { status: (await request.get(href)).status() };
      if (status !== 200) broken.push(`${status} ${href}`);
    }),
  );
  expect(broken).toEqual([]);
});
