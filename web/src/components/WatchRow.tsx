import { ArrowRight, Check, Plus } from "lucide-react";
import { Link } from "react-router";
import { preload } from "../app/pages";
import { condition, priceType } from "../data/labels";
import { readingsOf } from "../features/catalogue";
import { MAX_COMPARED, toggle, useSelection } from "../features/comparison";
import type { ManifestSource, Watch } from "../types/site";
import { euros, shortDate } from "../utils/format";
import { highlight } from "../utils/text";

export function Highlight({ text, query }: { text: string; query: string }) {
  if (!query) return text;
  let position = 0;
  return highlight(text, query).map((part) => {
    const key = position;
    position += part.text.length;
    return part.match ? (
      <mark key={key}>{part.text}</mark>
    ) : (
      <span key={key}>{part.text}</span>
    );
  });
}

export const watchName = (w: Pick<Watch, "brand" | "model" | "reference">) =>
  `${w.brand} ${w.model} ${w.reference}`;

export function CompareButton({
  watch,
  long = false,
}: {
  watch: Watch;
  long?: boolean;
}) {
  const selection = useSelection();
  const chosen = selection.includes(watch.watch_id);
  const full = !chosen && selection.length >= MAX_COMPARED;
  const Icon = chosen ? Check : Plus;
  return (
    <button
      type="button"
      className={long ? "secondary" : "compare"}
      aria-pressed={chosen}
      aria-label={long ? undefined : `Comparer ${watchName(watch)}`}
      disabled={full}
      title={
        full ? `Le comparateur accepte ${MAX_COMPARED} montres` : undefined
      }
      onClick={() => toggle(watch.watch_id)}
    >
      <Icon size={16} aria-hidden="true" />
      <span>
        {long
          ? chosen
            ? "Dans le comparateur"
            : "Ajouter au comparateur"
          : "Comparer"}
      </span>
    </button>
  );
}

/** One line of the index: identity, then one price with its nature, its source and its date. */
export function WatchRow({
  watch,
  sources,
  query = "",
  preferred,
}: {
  watch: Watch;
  sources: readonly ManifestSource[];
  query?: string;
  preferred?: string;
}) {
  const readings = readingsOf(watch);
  const price = readings.find((p) => p.price_type === preferred) ?? readings[0];
  const others = readings.length - 1;
  const path = `/montres/${watch.watch_id}`;
  const ahead = () => void preload(path);
  return (
    <li className="card">
      <div className="identity">
        <span className="kicker">
          <Highlight text={watch.brand} query={query} />
        </span>
        <h3>
          <Link
            to={path}
            aria-label={`${watchName(watch)}, voir la fiche`}
            onPointerEnter={ahead}
            onFocus={ahead}
          >
            <Highlight text={watch.model} query={query} />
          </Link>
        </h3>
        <span className="mono">
          <Highlight text={watch.reference} query={query} />
        </span>
      </div>
      <div className="reading">
        {price ? (
          <>
            <span>
              {priceType(price.price_type)} · {condition(price.price_type)}
            </span>
            <b>{euros(price.price_eur)}</b>
            <small>
              {sources.find((s) => s.source_id === price.source_id)?.provider ??
                price.source_id}
              , {shortDate(price.observed_on)}
              {others > 0 && ` · + ${others} prix`}
            </small>
          </>
        ) : (
          <span>Prix indisponible</span>
        )}
      </div>
      <CompareButton watch={watch} />
      <ArrowRight className="go" size={19} aria-hidden="true" />
    </li>
  );
}
