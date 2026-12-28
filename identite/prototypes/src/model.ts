import snapshot from "./snapshot.json" with { type: "json" };
export const { watches, stats, sources, byBrand, pairs, warnings, day } =
  snapshot;
export type Watch = (typeof watches)[number];
export const brands = [...new Set(watches.map((w) => w.brand))].sort();
export const priced = watches.filter((w) => w.prices.length);
export const featured = [
  "NJ0150-81E",
  "SRPB41",
  "T137.410.11.091.00",
  "C032.207.11.056.00",
].map((ref) => watches.find((w) => w.reference === ref)!);
export const number = (n: number) => n.toLocaleString("fr-FR");
export const euros = (n: number | null) =>
  n === null
    ? "Donnée indisponible"
    : n.toLocaleString("fr-FR", {
        style: "currency",
        currency: "EUR",
        minimumFractionDigits: Number.isInteger(n) ? 0 : 2,
      });
export const date = (day: string) =>
  new Date(day + "T12:00:00Z").toLocaleDateString("fr-FR", {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
export const src = (id: string) => sources.find((s) => s.source_id === id)!;
export const types: Record<string, string> = {
  retail_list: "Prix conseillé",
  retail_offer: "Prix affiché",
  hammer_with_fees: "Adjugé, frais compris",
  auction_result: "Adjugé, frais non précisés",
  sold: "Vente confirmée",
};
export const movements: Record<string, string> = {
  automatic: "Automatique",
  manual: "Manuel",
  quartz: "Quartz",
  solar: "Solaire",
};
export const materials: Record<string, string> = {
  steel: "Acier",
  steel_white_gold: "Acier et or blanc",
  titanium: "Titane",
  titanium_steel: "Titane et acier",
  steel_ceramic: "Acier et céramique",
};
export const normalize = (text: string) =>
  text
    .normalize("NFD")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
export const pages = [
  "Accueil",
  "Explorer",
  "Analyse",
  "Méthodologie",
  "Fiche",
  "Composants",
  "Comparer",
];
export const paths = [
  "accueil",
  "explorer",
  "analyse",
  "methode",
  "fiche",
  "composants",
  "comparer",
];
export type Go = (page: number, id?: string) => void;
export const names = ["Atelier", "Observatoire", "Manufacture"];
export const titles = [
  "L’Atelier horloger",
  "L’Observatoire",
  "La Manufacture contemporaine",
];
export const fontNames = ["EB Garamond", "Source Serif 4", "Manrope"];
export const tokens = [
  "Fond principal",
  "Fond secondaire",
  "Texte principal",
  "Texte secondaire",
  "Bordures",
  "Primaire",
  "Secondaire",
  "Accent",
  "Disponible",
  "Vigilance",
  "Erreur",
];
export const colors = [
  [
    "#F8F5EC",
    "#F0EBDD",
    "#25251F",
    "#625D52",
    "#C9C1AD",
    "#292A24",
    "#625D52",
    "#875626",
    "#316148",
    "#815016",
    "#9C382D",
  ],
  [
    "#FCFBF7",
    "#EBEFF3",
    "#101E33",
    "#455569",
    "#B7BFCA",
    "#112847",
    "#36587A",
    "#922D45",
    "#226047",
    "#774D0F",
    "#A32A29",
  ],
  [
    "#101514",
    "#1C2422",
    "#F1F4F0",
    "#B4C0BA",
    "#46514F",
    "#EBF2EE",
    "#9AB2AA",
    "#93D9B6",
    "#96DFBA",
    "#F6CA8C",
    "#FFADA4",
  ],
];
export const theme = (d: number) =>
  Object.fromEntries(
    [
      "bg",
      "paper",
      "ink",
      "muted",
      "line",
      "primary",
      "second",
      "accent",
      "ok",
      "warn",
      "error",
    ].map((key, i) => ["--" + key, colors[d][i]]),
  );
export const metrics: Record<string, string[]> = {
  Personnalité: [
    "Carnet de précision",
    "Publication de recherche",
    "Catalogue industriel",
  ],
  Lisibilité: [
    "Titres aérés, petits repères à surveiller",
    "Lecture dense, colonnes alignées",
    "Forte hiérarchie en lumière douce",
  ],
  Originalité: [
    "Planche gravée et règle de mesure",
    "Une éditoriale guidée par la distribution",
    "Détail de matière en plein cadre",
  ],
  "Crédibilité horlogère": [
    "Gestes de l’établi",
    "Méthode et documentation",
    "Finition du métal et du cadran",
  ],
  Visualisations: [
    "Intervalles fins et losanges",
    "Plages et points de médiane",
    "Segments francs et curseurs",
  ],
  Performance: [
    "Gravure WebP de 421 ko",
    "Graphique HTML sans photo",
    "Macro WebP de 399 ko",
  ],
  Accessibilité: [
    "Contraste des tons bronze à préserver",
    "Gérer la densité sur petit écran",
    "Vérifier la lecture au soleil",
  ],
  Complexité: [
    "Illustrations à harmoniser",
    "Hiérarchie à maintenir à chaque édition",
    "Cadrages à adapter aux formats",
  ],
  Pérennité: [
    "Dépend du fonds de gravures",
    "Structure stable, sujets renouvelables",
    "Dépend de la cohérence des visuels",
  ],
};
