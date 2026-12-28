/** Wording of Phase 04A. An unknown value is shown as it is rather than hidden. */
const PRICE_TYPES: Record<string, string> = {
  retail_list: "Prix conseillé",
  retail_offer: "Prix affiché",
  asking: "Prix demandé",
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
  CH: "Suisse",
  FR: "France",
  GB: "Royaume-Uni",
  HK: "Hong Kong",
  MC: "Monaco",
  US: "États-Unis",
};

export const NEW_WATCH_TYPES = ["retail_list", "retail_offer"] as const;
export const isNewWatchPrice = (type: string) =>
  (NEW_WATCH_TYPES as readonly string[]).includes(type);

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
