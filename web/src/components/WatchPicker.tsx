import { Search } from "lucide-react";
import { useId, useState, type KeyboardEvent, type ReactNode } from "react";
import { condition } from "../data/labels";
import { readingsOf, suggest } from "../features/catalogue";
import type { Watch } from "../types/site";
import { euros, plural } from "../utils/format";
import { Highlight } from "./WatchRow";

/** Combobox: the focus stays in the field, the arrows move through the suggestions. */
export function WatchPicker({
  label,
  watches,
  onPick,
  onSubmit,
  children,
}: {
  label: string;
  watches: readonly Watch[];
  onPick: (watch: Watch) => void;
  /** Enter without a chosen suggestion. */
  onSubmit?: (query: string) => void;
  children?: (query: string) => ReactNode;
}) {
  const id = useId();
  const [query, setQuery] = useState("");
  const [active, setActive] = useState(-1);
  const { total, groups } = suggest(watches, query);
  const flat = groups.flatMap((g) => g.watches);
  const pick = (watch: Watch) => {
    setQuery("");
    setActive(-1);
    onPick(watch);
  };
  function onKeyDown(event: KeyboardEvent) {
    const moves: Record<string, number> = {
      ArrowDown: (active + 1) % flat.length,
      ArrowUp: active <= 0 ? flat.length - 1 : active - 1,
    };
    const move = moves[event.key];
    if (move !== undefined && flat.length) {
      event.preventDefault();
      setActive(move);
      document
        .getElementById(`${id}-${move}`)
        ?.scrollIntoView({ block: "nearest" });
    } else if (event.key === "Enter") {
      event.preventDefault();
      const chosen = flat[active] ?? (total === 1 ? flat[0] : undefined);
      if (chosen) pick(chosen);
      else if (query.trim()) onSubmit?.(query.trim());
    } else if (event.key === "Escape" && query) {
      event.preventDefault();
      event.stopPropagation();
      setQuery("");
      setActive(-1);
    }
  }
  const status = !query.trim()
    ? ""
    : total
      ? `${plural(total, "référence trouvée", "références trouvées")}${total > flat.length ? `, ${flat.length} affichées` : ""}`
      : "Aucune référence trouvée. Vérifiez la référence ou essayez la marque.";
  return (
    <div className="picker">
      <label htmlFor={id}>{label}</label>
      <span className="input">
        <Search size={18} aria-hidden="true" />
        <input
          id={id}
          type="text"
          role="combobox"
          autoComplete="off"
          spellCheck={false}
          aria-expanded={flat.length > 0}
          aria-controls={`${id}-list`}
          aria-autocomplete="list"
          aria-activedescendant={
            active >= 0 && flat[active] ? `${id}-${active}` : undefined
          }
          placeholder="Marque, modèle ou référence"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setActive(-1);
          }}
          onKeyDown={onKeyDown}
        />
      </span>
      <p className="note" role="status">
        {status}
      </p>
      <div
        id={`${id}-list`}
        className="suggestions"
        role="listbox"
        aria-label="Références proposées"
      >
        {groups.map((g) => (
          <div key={g.brand} role="group" aria-label={g.brand}>
            <div className="kicker" aria-hidden="true">
              {g.brand}
            </div>
            {g.watches.map((watch) => {
              const index = flat.indexOf(watch);
              const [price] = readingsOf(watch);
              return (
                // The keyboard goes through the field above, as the combobox pattern requires.
                // oxlint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/interactive-supports-focus
                <div
                  key={watch.watch_id}
                  id={`${id}-${index}`}
                  role="option"
                  aria-selected={index === active}
                  onPointerMove={() => setActive(index)}
                  onClick={() => pick(watch)}
                >
                  <strong>
                    <Highlight text={watch.model} query={query} />
                  </strong>{" "}
                  <span className="mono">
                    <Highlight text={watch.reference} query={query} />
                  </span>{" "}
                  <span>
                    {price ? (
                      <>
                        {euros(price.price_eur)}{" "}
                        <small>{condition(price.price_type)}</small>
                      </>
                    ) : (
                      "Sans prix"
                    )}
                  </span>
                </div>
              );
            })}
          </div>
        ))}
      </div>
      {children?.(query.trim())}
    </div>
  );
}
