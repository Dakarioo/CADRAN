/** « T137.410.11 », « t137 410 11 » and « T137/410/11 » become the same text. */
export function normalize(text: string): string {
  return text
    .normalize("NFD")
    .toLowerCase()
    .replace(/[^a-z0-9]/g, "");
}

export function queryTokens(query: string): string[] {
  return query.split(/\s+/).map(normalize).filter(Boolean);
}

/** Splits a text so that the parts matching the query can be marked, in its original spelling. */
export function highlight(
  text: string,
  query: string,
): { text: string; match: boolean }[] {
  let flat = "";
  const origin: number[] = [];
  const characters = [...text];
  characters.forEach((character, index) => {
    for (const letter of normalize(character)) {
      flat += letter;
      origin.push(index);
    }
  });
  const marked = new Set<number>();
  for (const token of queryTokens(query)) {
    const start = flat.indexOf(token);
    if (start < 0) continue;
    const first = origin[start]!;
    const last = origin[start + token.length - 1]!;
    for (let i = first; i <= last; i++) marked.add(i);
  }
  const segments: { text: string; match: boolean }[] = [];
  characters.forEach((character, index) => {
    const match = marked.has(index);
    const previous = segments.at(-1);
    if (previous?.match === match) previous.text += character;
    else segments.push({ text: character, match });
  });
  return segments;
}
