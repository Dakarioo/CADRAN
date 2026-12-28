import type { Watch } from "../types/site";
import type { PageName } from "./pages";

export interface Meta {
  title: string;
  description: string;
  index: boolean;
}
export const SITE_NAME = "CADRAN";
const TITLE = "CADRAN, observatoire des prix et des références horlogères";

const PAGES: Record<Exclude<PageName, "watch">, Meta> = {
  home: {
    title: TITLE,
    description:
      "Prix conseillés, prix affichés et résultats d’enchères de montres, relevés dans des sources ouvertes et présentés avec leur date et leur origine.",
    index: true,
  },
  explore: {
    title: "Explorer les montres · CADRAN",
    description:
      "Catalogue de références horlogères vérifiées une à une, avec leurs caractéristiques et leurs prix du neuf lorsqu’ils sont connus.",
    index: true,
  },
  market: {
    title: "Le marché en données · CADRAN",
    description:
      "Distribution des prix par marque, comparaison entre prix conseillé et prix affiché, couverture des sources et limites de lecture.",
    index: true,
  },
  compare: {
    title: "Comparer des montres · CADRAN",
    description:
      "De deux à quatre références côte à côte : caractéristiques, prix de même nature, sources et dates.",
    index: true,
  },
  method: {
    title: "Méthodologie et sources · CADRAN",
    description:
      "Sources, licences, règles de rapprochement, calculs et limites de CADRAN, observatoire horloger fondé sur des données ouvertes.",
    index: true,
  },
  legal: {
    title: "Mentions légales · CADRAN",
    description:
      "Éditeur, hébergeur, données personnelles et droits sur les données du site CADRAN.",
    index: true,
  },
  missing: {
    title: "Page introuvable · CADRAN",
    description: "Cette page n’existe pas.",
    index: false,
  },
};

export function metaOf(
  page: PageName,
  watch?: Pick<Watch, "brand" | "model" | "reference" | "prices">,
): Meta {
  if (page !== "watch") return PAGES[page];
  if (!watch) return { ...PAGES.missing, title: "Fiche montre · CADRAN" };
  const name = `${watch.brand} ${watch.model} ${watch.reference}`;
  return {
    title: `${name} · CADRAN`,
    description: watch.prices.length
      ? `${name} : caractéristiques vérifiées et prix du neuf, avec leur nature, leur source et leur date.`
      : `${name} : caractéristiques vérifiées. Aucun prix autorisé n’est disponible pour cette référence.`,
    index: true,
  };
}
