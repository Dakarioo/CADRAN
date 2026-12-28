import { screen, waitFor, within } from "@testing-library/react";
import { expect, it, describe, vi } from "vitest";
import type { MarketOverview, PriceHistory } from "../../src/types/exports";
import type { WatchFile } from "../../src/types/site";
import { document as read, serveData } from "../data";
import { currentAddress, flat, open } from "./render";

const heading = (name: string | RegExp) =>
  screen.findByRole("heading", { level: 1, name });
const page = () => flat(document.querySelector("main")?.textContent);

describe("navigation", () => {
  it.each([
    ["/", /Observer/],
    ["/explorer", "Explorer les montres"],
    ["/montres/citizen-nj015081e", "Tsuyosa"],
    ["/marche", "Le marché en données"],
    ["/comparer", "Comparer des montres"],
    ["/methodologie", "Méthodologie et sources"],
    ["/mentions-legales", "Mentions légales"],
    ["/ailleurs", /introuvable/],
  ])("%s s’affiche", async (path, title) => {
    open(path);
    await heading(title);
    expect(screen.getAllByRole("heading", { level: 1 })).toHaveLength(1);
    expect(page()).not.toMatch(/undefined|NaN|null/);
  });

  it("change de page, de titre et d’état actif", async () => {
    const user = open("/");
    await heading(/Observer/);
    const menu = screen.getByRole("navigation", {
      name: "Navigation principale",
    });
    await user.click(within(menu).getByRole("link", { name: "Marché" }));
    await heading("Le marché en données");
    expect(document.title).toMatch(/marché/i);
    expect(within(menu).getByRole("link", { current: "page" })).toHaveProperty(
      "textContent",
      "Marché",
    );
    expect(document.activeElement).toBe(document.querySelector("main"));
  });
});

describe("accueil", () => {
  it("reprend les totaux publiés, sans les recalculer", async () => {
    const { totals } = read<MarketOverview>("exports/market_overview").data;
    open("/");
    await heading(/Observer/);
    for (const value of [
      totals.references,
      totals.brands,
      totals.priced_watches,
    ])
      expect(page()).toContain(String(value).replace(/\B(?=(\d{3})+$)/g, " "));
  });
});

describe("catalogue", () => {
  const lines = () => document.querySelectorAll(".card").length;
  it("cherche, filtre, et garde la recherche dans l’adresse", async () => {
    const user = open("/explorer");
    await heading("Explorer les montres");
    expect(lines()).toBe(24);
    await user.type(
      screen.getByRole("searchbox", { name: "Rechercher" }),
      "tsuyosa",
    );
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Prix du neuf" }),
      "Les deux prix",
    );
    expect(currentAddress()).toBe("/explorer?q=tsuyosa&prix=both");
    expect(lines()).toBeGreaterThan(0);
    for (const card of document.querySelectorAll(".card"))
      expect(card.textContent).toContain("Tsuyosa");
    await user.click(screen.getByRole("button", { name: "Réinitialiser" }));
    expect(currentAddress()).toBe("/explorer");
    expect(lines()).toBe(24);
  });
  it("relit une adresse partagée et tourne les pages", async () => {
    const user = open("/explorer?marque=Citizen&page=2");
    await heading("Explorer les montres");
    expect(screen.getByText(/^Page 2 sur/)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Page suivante" }));
    expect(currentAddress()).toContain("page=3");
  });
  it("explique une recherche sans résultat", async () => {
    const user = open("/explorer?q=zzzz");
    await screen.findByRole("heading", { name: "Aucune référence trouvée" });
    await user.click(
      screen.getByRole("button", { name: "Voir tout le catalogue" }),
    );
    expect(lines()).toBe(24);
  });
  it("dit qu’un prix manque au lieu d’en proposer un", async () => {
    open("/explorer?marque=Rolex");
    await heading("Explorer les montres");
    expect(screen.getAllByText("Prix indisponible").length).toBe(lines());
  });
});

describe("fiche", () => {
  it("sépare les prix par nature, avec source et date", async () => {
    open("/montres/citizen-nj015081e");
    await heading("Tsuyosa");
    expect(page()).toContain("299 €");
    expect(page()).toContain("223,80 €");
    expect(page()).toContain("−25,2 %");
    expect(page()).toContain("Relevé le 28 décembre 2026");
    expect(page()).not.toMatch(/prix moyen|cote de|valeur estimée/i);
  });
  it("affiche la phrase convenue tant que l’historique est court", async () => {
    open("/montres/citizen-nj015081e");
    await heading("Tsuyosa");
    expect(page()).toContain(
      "Historique insuffisant pour présenter une évolution fiable.",
    );
    expect(document.querySelector("figure.series")).toBeNull();
  });
  it("trace la courbe dès que l’historique le permet", async () => {
    const file = structuredClone(read<WatchFile>("montres/citizen-nj015081e"));
    const series = file.watch.history[0]!;
    const [point] = series.points;
    series.points = ["2026-11-01", "2026-11-20", "2026-12-28"].map(
      (observed_on) => ({ ...point!, observed_on }),
    );
    serveData({ "montres/citizen-nj015081e": { body: JSON.stringify(file) } });
    open("/montres/citizen-nj015081e");
    await heading("Tsuyosa");
    const figure = document.querySelector("figure.series")!;
    expect(flat(figure.textContent)).toContain("du 1er novembre 2026");
    expect(screen.getByRole("table").querySelectorAll("tbody tr")).toHaveLength(
      3,
    );
  });
  it("ne montre aucun prix pour une référence non couverte", async () => {
    open("/montres/rolex-126610ln");
    await heading("Submariner Date");
    expect(document.querySelector("article")!.textContent).not.toContain("€");
  });
  it("annonce une référence inconnue", async () => {
    open("/montres/inconnue");
    await heading("Référence introuvable");
  });
});

describe("marché", () => {
  it("change de périmètre sans mélanger les natures", async () => {
    const user = open("/marche");
    await heading("Le marché en données");
    const { statistics } = read<MarketOverview>("exports/market_overview").data;
    for (const s of statistics) {
      const tab = document.getElementById(`${s.source_id}.${s.price_type}`)
        ? document.getElementById(`${s.source_id}.${s.price_type}`)!
        : [...document.querySelectorAll<HTMLElement>(".tabs button")].find(
            (b) =>
              flat(b.textContent).endsWith(
                String(s.listings).replace(/\B(?=(\d{3})+$)/g, " "),
              ),
          )!;
      await user.click(tab);
      const panel = document.querySelector(".readout")!;
      expect(flat(panel.textContent)).toContain(
        String(s.listings).replace(/\B(?=(\d{3})+$)/g, " "),
      );
    }
    expect(currentAddress()).toMatch(/^\/marche\?/);
  });
  it("donne les valeurs des graphiques dans des tableaux", async () => {
    open("/marche");
    await heading("Le marché en données");
    expect(screen.getAllByRole("table").length).toBeGreaterThanOrEqual(3);
    expect(page()).toContain("Effectif insuffisant");
  });
  it("ne publie pas l’indice que le moteur refuse", async () => {
    const history = read<PriceHistory>("exports/price_history");
    expect(
      history.data.constant_indexes.every(
        (i) => i.status === "insufficient_data",
      ),
    ).toBe(true);
    open("/marche");
    await heading("Le marché en données");
    expect(page()).toContain("Indice à composition constante : non publié.");
    expect(document.querySelector("figure.series")).toBeNull();
  });
});

describe("évolution", () => {
  // Invented series: no source has enough dates yet. They stay in this test.
  const withHistory = (days: string[]) => {
    const history = structuredClone(
      read<PriceHistory>("exports/price_history"),
    );
    const series = history.data.series.find(
      (s) => s.price_type === "retail_list" && s.brand === null,
    )!;
    const [point] = series.points;
    series.points = days.map((day, i) => ({
      ...point!,
      day,
      median_eur: 280 + i,
    }));
    return { "exports/price_history": { body: JSON.stringify(history) } };
  };
  const weekly = (count: number) =>
    Array.from({ length: count }, (_, i) =>
      new Date(Date.UTC(2026, 6, 6 + i * 7)).toISOString().slice(0, 10),
    );

  it("trace la médiane et propose les périodes utiles", async () => {
    serveData(withHistory(weekly(20)));
    const user = open("/marche");
    await heading("Le marché en données");
    expect(document.querySelectorAll("figure.series")).toHaveLength(1);
    const values = () =>
      within(screen.getByRole("table", { name: /^Médiane, / })).getAllByRole(
        "row",
      ).length - 1;
    expect(values()).toBe(20);
    await user.selectOptions(
      screen.getByRole("combobox", { name: "Période" }),
      "90 derniers jours",
    );
    expect(values()).toBe(13);
    expect(currentAddress()).toContain("periode=90");
  });
  it("interrompt la ligne où des relevés manquent", async () => {
    const days = weekly(12);
    serveData(withHistory([...days.slice(0, 5), ...days.slice(8)]));
    open("/marche");
    await heading("Le marché en données");
    expect(document.querySelectorAll("figure.series .line")).toHaveLength(2);
  });
  it("ne trace rien sur quatre dates", async () => {
    serveData(withHistory(weekly(4)));
    open("/marche");
    await heading("Le marché en données");
    expect(document.querySelector("figure.series")).toBeNull();
    expect(page()).toContain("4 dates disponibles");
  });
});

describe("comparateur", () => {
  it("compose une sélection, l’inscrit dans l’adresse, puis la réduit", async () => {
    const user = open("/comparer");
    await heading("Comparer des montres");
    const field = screen.getByRole("combobox", { name: "Ajouter une montre" });
    await user.type(field, "nj015081e");
    await user.keyboard("{Enter}");
    await user.type(field, "srpd55");
    await user.keyboard("{ArrowDown}{Enter}");
    expect(currentAddress()).toBe(
      "/comparer?refs=citizen-nj015081e,seiko-srpd55",
    );
    const table = screen.getByRole("table");
    expect(within(table).getAllByRole("columnheader")).toHaveLength(3);
    expect(page()).toContain("21 € de plus");
    await user.click(
      screen.getByRole("button", { name: /Retirer Citizen Tsuyosa/ }),
    );
    expect(currentAddress()).toBe("/comparer?refs=seiko-srpd55");
  });
  it("n’affiche que les différences sur demande", async () => {
    const user = open("/comparer?refs=citizen-nj015081e,seiko-srpd55");
    await heading("Comparer des montres");
    expect(screen.getByRole("rowheader", { name: /Lancement/ })).toBeTruthy();
    await user.click(
      screen.getByRole("checkbox", { name: /caractéristiques différentes/ }),
    );
    expect(screen.queryByRole("rowheader", { name: /Lancement/ })).toBeNull();
    expect(screen.getByRole("rowheader", { name: /Diamètre/ })).toBeTruthy();
  });
  it("ne calcule rien entre un prix conseillé et un prix absent", async () => {
    open("/comparer?refs=citizen-nj015081e,rolex-126610ln");
    await heading("Comparer des montres");
    expect(page()).toContain("Aucun écart n’est calculé.");
    expect(page()).not.toMatch(/de plus que/);
  });
  it("accepte quatre montres et refuse la cinquième", async () => {
    const user = open("/explorer?marque=Citizen");
    await heading("Explorer les montres");
    const buttons = screen.getAllByRole("button", { name: /^Comparer / });
    for (const button of buttons.slice(0, 4)) await user.click(button);
    expect(buttons[4]).toHaveProperty("disabled", true);
    expect(buttons[0]).toHaveProperty("disabled", false);
    const tray = screen.getByRole("complementary", {
      name: "Sélection du comparateur",
    });
    await user.click(within(tray).getByRole("link", { name: "Comparer" }));
    await heading("Comparer des montres");
    expect(currentAddress().split(",")).toHaveLength(4);
  });
});

describe("recherche générale", () => {
  it("s’ouvre avec / et mène à une fiche au clavier", async () => {
    const user = open("/");
    await heading(/Observer/);
    await user.keyboard("/");
    const field = await screen.findByRole("combobox", {
      name: "Marque, modèle ou référence",
    });
    await waitFor(() => expect(document.activeElement).toBe(field));
    await user.keyboard("tsuyosa{ArrowDown}{ArrowDown}");
    const options = screen.getAllByRole("option");
    expect(options[1]!.getAttribute("aria-selected")).toBe("true");
    expect(field.getAttribute("aria-activedescendant")).toBe(options[1]!.id);
    await user.keyboard("{Enter}");
    await heading("Tsuyosa");
  });
  it("laisse désactiver le raccourci", async () => {
    const user = open("/");
    await heading(/Observer/);
    await user.keyboard("/");
    await user.click(
      await screen.findByRole("checkbox", { name: /touche \// }),
    );
    await user.click(screen.getByRole("button", { name: "Fermer" }));
    await user.keyboard("/");
    expect(document.querySelector("dialog")).toBeNull();
  });
});

describe("méthodologie", () => {
  it("nomme les limites et propose tous les fichiers", async () => {
    open("/methodologie");
    await heading("Méthodologie et sources");
    expect(
      screen.getByRole("heading", {
        name: "Ce que CADRAN ne mesure pas encore",
      }),
    ).toBeTruthy();
    const { files } = read<{ files: object }>("manifest");
    for (const name of Object.keys(files))
      expect(
        screen
          .getByRole("link", { name: new RegExp(name) })
          .getAttribute("href"),
      ).toContain(`data/exports/${name}`);
  });
  it("distingue relevé, calcul et publication", async () => {
    open("/methodologie");
    await heading("Méthodologie et sources");
    const dates = document.getElementById("dates")!;
    expect(flat(dates.textContent)).toContain("28 décembre 2026");
    expect(dates.textContent).toMatch(/Calcul/);
    expect(dates.textContent).toMatch(/Publication du site/);
  });
});

describe("données indisponibles", () => {
  it.each([
    ["offline" as const, "Relevé indisponible"],
    [{ body: "<html>" }, "Relevé illisible"],
    [
      {
        body: JSON.stringify({
          ...read("exports/market_overview"),
          schema_version: "9.0",
        }),
      },
      "Version incompatible",
    ],
    [
      {
        body: JSON.stringify({
          ...read("exports/market_overview"),
          data_origin: "synthetic",
        }),
      },
      "Données refusées",
    ],
  ])("cas %#", async (answer, title) => {
    serveData({ "exports/market_overview": answer });
    open("/marche");
    await heading(title);
    expect(page()).not.toMatch(/\d €/);
  });
  it("se rétablit sans recharger la page", async () => {
    serveData({ catalogue: "offline" });
    const user = open("/explorer");
    await heading("Relevé indisponible");
    serveData();
    await user.click(screen.getByRole("button", { name: "Réessayer" }));
    await heading("Explorer les montres");
  });
  it("prévient quand le relevé est ancien", async () => {
    vi.useFakeTimers({
      now: new Date("2027-01-10T10:00:00Z"),
      toFake: ["Date"],
    });
    open("/explorer");
    await heading("Explorer les montres");
    expect(flat(document.body.textContent)).toContain("Relevé ancien");
  });
  it("ne prévient pas pour un relevé récent", async () => {
    vi.useFakeTimers({
      now: new Date("2026-12-29T10:00:00Z"),
      toFake: ["Date"],
    });
    open("/explorer");
    await heading("Explorer les montres");
    expect(document.body.textContent).not.toContain("Relevé ancien");
  });
});
