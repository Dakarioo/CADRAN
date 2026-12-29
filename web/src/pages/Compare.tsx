import { X } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useNavigate, useSearchParams } from "react-router";
import { External, TextLink } from "../components/Links";
import { Notice, Pending } from "../components/States";
import { Stamp } from "../components/Brand";
import { WatchPicker } from "../components/WatchPicker";
import { watchName } from "../components/WatchRow";
import { condition, priceType, SECOND_HAND } from "../data/labels";
import { useResources } from "../data/store";
import { featured } from "../features/catalogue";
import {
  comparisonPath,
  MAX_COMPARED,
  MIN_COMPARED,
  parseSelection,
  priceRows,
  rows,
  select,
  useSelection,
  type PriceRow,
} from "../features/comparison";
import type { Manifest, Watch } from "../types/site";
import { euros, percent, shortDate } from "../utils/format";

export default function Compare() {
  const resource = useResources(["manifest", "catalogue"]);
  const [params] = useSearchParams();
  const navigate = useNavigate();
  const selection = useSelection();
  const address = params.get("refs");
  // An address with references wins, so that a shared link shows what its sender saw.
  const ids = address === null ? selection : parseSelection(address);
  const signature = ids.join(",");
  useEffect(() => {
    if (address !== null) select(parseSelection(address));
  }, [address]);
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, { watches }] = resource.data;
  const compared = ids.flatMap(
    (id) => watches.find((w) => w.watch_id === id) ?? [],
  );
  const change = (next: string[]) => {
    select(next);
    void navigate(comparisonPath(next), { replace: true });
  };
  const remove = (id: string) => change(ids.filter((i) => i !== id));
  const examples = featured(watches).slice(0, 3);
  const unknown = ids.length - compared.length;

  return (
    <section className="wrap page">
      <p className="mobileStamp">
        <Stamp day={manifest.data_as_of} />
      </p>
      <h1>Comparer des montres</h1>
      <p className="intro">
        De {MIN_COMPARED} à {MAX_COMPARED} références côte à côte. Un écart de
        prix n’est calculé qu’entre deux prix de même nature, donnés par la même
        source.
      </p>
      {compared.length < MAX_COMPARED ? (
        <WatchPicker
          label="Ajouter une montre"
          watches={watches.filter((w) => !ids.includes(w.watch_id))}
          onPick={(w) =>
            change([...compared.map((c) => c.watch_id), w.watch_id])
          }
        />
      ) : (
        <p className="note">
          Le comparateur est complet. Retirez une montre pour en ajouter une
          autre.
        </p>
      )}
      {unknown > 0 && (
        <Notice kind="warning">
          {unknown > 1
            ? "Des références demandées n’existent pas"
            : "Une référence demandée n’existe pas"}{" "}
          dans le catalogue vérifié.
        </Notice>
      )}
      {compared.length >= MIN_COMPARED ? (
        <Comparison
          key={signature}
          watches={compared}
          manifest={manifest}
          remove={remove}
        />
      ) : (
        <div className="empty">
          <h2>
            {compared.length
              ? "Ajoutez une deuxième montre"
              : "Aucune montre sélectionnée"}
          </h2>
          <p>
            {compared[0]
              ? `${watchName(compared[0])} est prête à être comparée.`
              : "Cherchez une référence ci-dessus, ou ajoutez-en depuis le catalogue."}
          </p>
          <div className="actions">
            {!compared.length && examples.length >= MIN_COMPARED && (
              <TextLink
                to={comparisonPath(examples.map((w) => w.watch_id))}
                primary
              >
                Voir un exemple
              </TextLink>
            )}
            <TextLink to="/explorer">Parcourir le catalogue</TextLink>
          </div>
        </div>
      )}
    </section>
  );
}

function Comparison({
  watches,
  manifest,
  remove,
}: {
  watches: Watch[];
  manifest: Manifest;
  remove: (id: string) => void;
}) {
  const [onlyDifferences, setOnlyDifferences] = useState(false);
  const facts = rows(watches);
  const prices = priceRows(watches);
  const shown = facts.filter((r) => !onlyDifferences || r.differs);
  const provider = (id: string) =>
    manifest.sources.find((s) => s.source_id === id)?.provider ?? id;
  const names = watches.map(watchName);
  return (
    <>
      <label className="check">
        <input
          type="checkbox"
          checked={onlyDifferences}
          onChange={(e) => setOnlyDifferences(e.target.checked)}
        />
        N’afficher que les caractéristiques différentes
      </label>
      {/* Explicit roles: on a narrow screen the table is laid out in blocks, and must remain a table. */}
      <table
        className={watches.length > 2 ? "versus many" : "versus"}
        role="table"
        style={{ "--n": watches.length } as React.CSSProperties}
      >
        <caption className="sr">Comparaison de {names.join(", ")}</caption>
        <thead role="rowgroup">
          <tr role="row">
            <th role="columnheader" scope="col">
              <span className="sr">Critère</span>
            </th>
            {watches.map((w) => (
              <th key={w.watch_id} role="columnheader" scope="col">
                <span className="kicker">{w.brand}</span>
                <Link to={`/montres/${w.watch_id}`}>{w.model}</Link>
                <span className="mono">{w.reference}</span>
                <button
                  type="button"
                  className="square"
                  aria-label={`Retirer ${watchName(w)}`}
                  onClick={() => remove(w.watch_id)}
                >
                  <X size={16} aria-hidden="true" />
                </button>
              </th>
            ))}
          </tr>
        </thead>
        <tbody role="rowgroup">
          {shown.map((row) => (
            <tr
              key={row.label}
              role="row"
              className={row.differs ? "differs" : undefined}
            >
              <th role="rowheader" scope="row">
                {row.label}
                {row.differs && <small>valeurs différentes</small>}
              </th>
              {row.values.map((value, i) => (
                <td
                  key={watches[i]!.watch_id}
                  role="cell"
                  data-reference={watches[i]!.reference}
                >
                  {value ?? <span className="absent">Non renseigné</span>}
                </td>
              ))}
            </tr>
          ))}
          {prices.map((row) => (
            <tr
              key={`${row.price_type} ${row.source_id}`}
              role="row"
              className={row.gap?.eur ? "differs" : undefined}
            >
              <th role="rowheader" scope="row">
                {priceType(row.price_type)}
                <small>
                  {provider(row.source_id)}, {condition(row.price_type)}
                </small>
              </th>
              {row.prices.map((price, i) => (
                <td
                  key={watches[i]!.watch_id}
                  role="cell"
                  data-reference={watches[i]!.reference}
                >
                  {price ? (
                    <>
                      <strong>{euros(price.price_eur)}</strong>
                      <small>Relevé le {shortDate(price.observed_on)}</small>
                      {price.url && (
                        <External href={price.url}>Source</External>
                      )}
                    </>
                  ) : (
                    <span className="absent">Indisponible</span>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {onlyDifferences && !shown.length && (
        <p className="note">
          Aucune différence entre les caractéristiques connues.
        </p>
      )}
      <section className="reading-prices">
        <h2>Lecture des prix</h2>
        {prices.length ? (
          prices.map((row) => (
            <Reading
              key={`${row.price_type} ${row.source_id}`}
              {...{ row, watches, provider }}
            />
          ))
        ) : (
          <Notice>
            Aucune de ces références n’a de prix autorisé : il n’y a rien à
            comparer.
          </Notice>
        )}
        {prices.length > 1 && (
          <p className="note">
            Deux natures de prix ne sont pas comparées d’une montre à l’autre :
            elles ne mesurent pas la même chose.
          </p>
        )}
      </section>
    </>
  );
}

function Reading({
  row,
  watches,
  provider,
}: {
  row: PriceRow;
  watches: Watch[];
  provider: (id: string) => string;
}) {
  const missing = watches.filter((_, i) => !row.prices[i]);
  const label = `${priceType(row.price_type)}, ${provider(row.source_id)}, ${condition(row.price_type)}`;
  if (!row.gap)
    return (
      <Notice>
        {label} : une seule montre a ce prix. Aucun écart n’est calculé.
      </Notice>
    );
  const { eur, ratio, lowWatch, highWatch } = row.gap;
  return (
    <p>
      <strong>{label}.</strong>{" "}
      {eur === 0
        ? "Les montres ont le même prix."
        : `${watchName(highWatch)} ${row.price_type === SECOND_HAND ? "est demandée" : "coûte"} ${euros(eur)} de plus que ${watchName(lowWatch)}, soit ${percent(ratio, { signed: true })}.`}
      {missing.length > 0 &&
        ` Sans ce prix : ${missing.map(watchName).join(", ")}.`}
    </p>
  );
}
