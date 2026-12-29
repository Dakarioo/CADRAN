/** Wording of Phase 04A. An unknown value is shown as it is rather than hidden. */
const PRICE_TYPES: Record<string, string> = {
  retail_list: "Prix conseillé",
  retail_offer: "Prix affiché",
  asking: "Prix demandé",
  asking_median: "Prix demandé, médiane",
  hammer: "Prix marteau, hors frais",
  hammer_with_fees: "Adjugé, frais compris",
  auction_result: "Adjugé, frais non précisés",
  sold: "Vente confirmée",
  provider_estimate: "Estimation d’un fournisseur",
  auction_estimate: "Estimation avant enchère",
};
const MOVEMENTS: Record<string, string> = {
  automatic: "Automatique",
  manual: "Manuel",
  quartz: "Quartz",
  solar: "Solaire",
};
const MATERIALS: Record<string, string> = {
  steel: "Acier",
  steel_white_gold: "Acier et or blanc",
  steel_yellow_gold: "Acier et or jaune",
  steel_rose_gold: "Acier et or rose",
  steel_platinum: "Acier et platine",
  yellow_gold: "Or jaune",
  white_gold: "Or blanc",
  rose_gold: "Or rose",
  platinum: "Platine",
  titanium: "Titane",
  titanium_steel: "Titane et acier",
  steel_ceramic: "Acier et céramique",
};
const GROUPS: Record<string, string> = {
  casual: "Décontractée",
  chronograph: "Chronographe",
  digital: "Numérique",
  diver: "Plongée",
  dress: "Habillée",
  field: "Terrain",
  pilot: "Aviateur",
  sport: "Sport",
  AE: "Émirats arabes unis",
  AU: "Australie",
  CA: "Canada",
  CH: "Suisse",
  DE: "Allemagne",
  FR: "France",
  GB: "Royaume-Uni",
  HK: "Hong Kong",
  HU: "Hongrie",
  IT: "Italie",
  JP: "Japon",
  LT: "Lituanie",
  MC: "Monaco",
  MY: "Malaisie",
  NL: "Pays-Bas",
  PL: "Pologne",
  SG: "Singapour",
  TH: "Thaïlande",
  TW: "Taïwan",
  US: "États-Unis",
};

export const NEW_WATCH_TYPES = ["retail_list", "retail_offer"] as const;
export const isNewWatchPrice = (type: string) =>
  (NEW_WATCH_TYPES as readonly string[]).includes(type);

/** Median of pre-owned watches, as the pages name it. The engine files it apart from the prices. */
export const SECOND_HAND = "asking_median";
/** A price of a new watch and one of a pre-owned watch never stand side by side without this word. */
export const condition = (type: string) =>
  type === SECOND_HAND ? "occasion" : "neuf";

export const priceType = (type: string) => PRICE_TYPES[type] ?? type;
export const movement = (value: string) => MOVEMENTS[value] ?? value;
export const material = (value: string) => MATERIALS[value] ?? value;
export const group = (value: string) => GROUPS[value] ?? value;

/** Sentences written by the engine: apostrophe, thousands kept together, one agreement it does not make. */
export const typeset = (sentence: string | null) =>
  (sentence ?? "")
    .replaceAll("'", "’")
    .replace(/(\d) (?=\d{3})/g, "$1\u202f")
    .replace(/^1 dates hebdomadaires/, "1 date hebdomadaire");

export function frequency(days: number): string {
  return days === 1 ? "Chaque jour" : `Tous les ${days} jours`;
}
