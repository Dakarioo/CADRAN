// The pages, what each one reads, and how its code is loaded. The browser and the prerendering share this file.
import type { ComponentType } from "react";
import { matchPath } from "react-router";
import { load, peek, type ResourceKey } from "../data/store";

export const PATHS = {
  home: "/",
  explore: "/explorer",
  watch: "/montres/:id",
  market: "/marche",
  compare: "/comparer",
  method: "/methodologie",
  legal: "/mentions-legales",
} as const;
export type PageName = keyof typeof PATHS | "missing";

type Page = ComponentType<{ id: string }>;
const importers: Record<PageName, () => Promise<{ default: Page }>> = {
  home: () => import("../pages/Home"),
  explore: () => import("../pages/Explore"),
  watch: () => import("../pages/WatchPage"),
  market: () => import("../pages/Market"),
  compare: () => import("../pages/Compare"),
  method: () => import("../pages/Methodology"),
  legal: () => import("../pages/Legal"),
  missing: () => import("../pages/Missing"),
};

const loaded = new Map<PageName, Page>();
export const pageComponent = (name: PageName) => loaded.get(name);
export async function loadPage(name: PageName): Promise<void> {
  if (!loaded.has(name)) loaded.set(name, (await importers[name]()).default);
}

export function matchPage(pathname: string): { name: PageName; id?: string } {
  for (const [name, path] of Object.entries(PATHS)) {
    const match = matchPath(path, pathname);
    if (match) return { name: name as PageName, id: match.params.id };
  }
  return { name: "missing" };
}

export function pageResources({
  name,
  id,
}: {
  name: PageName;
  id?: string;
}): ResourceKey[] {
  switch (name) {
    case "home":
      return [
        "manifest",
        "catalogue",
        "exports/market_overview",
        "exports/brands_summary",
      ];
    case "explore":
    case "compare":
      return ["manifest", "catalogue"];
    case "watch":
      return ["manifest", `montres/${id}`];
    case "market":
      return [
        "manifest",
        "catalogue",
        "exports/market_overview",
        "exports/brands_summary",
        "exports/price_comparison",
        "exports/source_coverage",
        "exports/price_history",
        // Known once the manifest has been read: this file does not exist without a source for it.
        ...(peek("manifest")?.second_hand
          ? (["exports/second_hand_market"] as const)
          : []),
      ];
    case "method":
      return [
        "manifest",
        "catalogue",
        "exports/market_overview",
        "exports/source_coverage",
        "exports/data_freshness",
        "exports/pipeline_status",
      ];
    default:
      return ["manifest"];
  }
}

/** Starts reading a page before the click ends. */
export async function preload(pathname: string): Promise<void> {
  const page = matchPage(pathname);
  await Promise.all([loadPage(page.name), ...pageResources(page).map(load)]);
  await Promise.all(pageResources(page).map(load));
}
