import { Link, useSearchParams } from "react-router";
import { TextLink } from "../components/Links";
import { Stamp } from "../components/Brand";
import { AreasFigure, inEuros } from "../components/SecondHand";
import { Notice, Pending } from "../components/States";
import { Figure, Table } from "../charts/Figure";
import { Histogram } from "../charts/Histogram";
import { Intervals } from "../charts/Intervals";
import { Pairs } from "../charts/Pairs";
import { Shares } from "../charts/Shares";
import { TimeSeries } from "../charts/TimeSeries";
import {
  group,
  isNewWatchPrice,
  priceType,
  SECOND_HAND,
  typeset,
} from "../data/labels";
import { useResources } from "../data/store";
import { brandsOf, readingsOf } from "../features/catalogue";
import {
  isMedianSeriesReadable,
  MIN_HISTORY_DAYS,
  MIN_MEDIAN_DATES,
  periods,
  since,
  type Point,
} from "../features/history";
import {
  GROUPINGS,
  groupings,
  isAuction,
  scopes,
  type Grouping,
  type GroupRow,
  type Scope,
} from "../features/market";
import type {
  PriceComparison,
  PriceHistory,
  SourceCoverage,
} from "../types/exports";
import type { Manifest, Watch } from "../types/site";
import { date, euros, number, percent, plural } from "../utils/format";
import { histogram, quantile } from "../utils/scale";

const VISIBLE = 10;
/** Below this number, bins of a histogram would mostly hold zero or one watch. */
const MIN_HISTOGRAM = 20;

export default function Market() {
  const resource = useResources([
    "manifest",
    "catalogue",
    "exports/market_overview",
    "exports/brands_summary",
    "exports/price_comparison",
    "exports/source_coverage",
    "exports/price_history",
  ]);
  const [params, setParams] = useSearchParams();
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, { watches }, market, brands, comparison, coverage, history] =
    resource.data;
  const all = scopes(market);
  const scope = all.find((s) => s.id === params.get("perimetre")) ?? all[0];
  const { totals } = market.data;
  const provider = (id: string) =>
    manifest.sources.find((s) => s.source_id === id)?.provider ?? id;
  const change = (values: Record<string, string>) => {
    const next = new URLSearchParams(params);
    for (const [key, value] of Object.entries(values)) {
      if (value) next.set(key, value);
      else next.delete(key);
    }
    setParams(next, { replace: true, preventScrollReset: true });
  };

  return (
    <div className="wrap page">
      <p className="mobileStamp">
        <Stamp day={manifest.data_as_of} />
      </p>
      <h1>Le marché en données</h1>
      <p className="intro">
        Chaque distribution décrit une source et une seule nature de prix. Ces
        sources sont des catalogues choisis par leurs éditeurs : leurs médianes
        ne sont pas celles du marché horloger.
      </p>
      <dl className="counts">
        <div>
          <dt>Références observées</dt>
          <dd>{number(totals.references)}</dd>
        </div>
        <div>
          <dt>Marques</dt>
          <dd>{number(totals.brands)}</dd>
        </div>
        <div>
          <dt>Prix exploitables</dt>
          <dd>{number(totals.priced_watches)}</dd>
        </div>
        <div>
          <dt>Références présentes dans deux sources</dt>
          <dd>{number(totals.references_in_several_sources)}</dd>
        </div>
      </dl>
      {scope ? (
        <Perimeter
          key={scope.id}
          {...{ scope, all, params, change, watches, history, provider }}
          rowsBy={groupings(scope, market, brands)}
          limits={
            manifest.sources.find((s) => s.source_id === scope.source_id)
              ?.coverage_limits ?? null
          }
        />
      ) : (
        <Notice>
          Aucune source n’autorise aujourd’hui la publication de statistiques.
        </Notice>
      )}
      {manifest.second_hand && (
        <PreOwned {...{ params, change, manifest, provider }} />
      )}
      <Between
        {...{ comparison, coverage, watches, manifest, provider }}
        first={manifest.second_hand ? 5 : 4}
      />
    </div>
  );
}

function Perimeter({
  scope,
  all,
  params,
  change,
  rowsBy,
  watches,
  history,
  provider,
  limits,
}: {
  scope: Scope;
  all: Scope[];
  params: URLSearchParams;
  change: (values: Record<string, string>) => void;
  rowsBy: Partial<Record<Grouping, GroupRow[]>>;
  watches: Watch[];
  history: PriceHistory;
  provider: (id: string) => string;
  limits: string | null;
}) {
  const wanted = params.get("groupe") as Grouping | null;
  const grouping: Grouping = wanted && rowsBy[wanted] ? wanted : "marque";
  const rows = rowsBy[grouping]!;
  const brand = rowsBy.marque!.find((r) => r.name === params.get("marque"));
  const expanded = params.get("lignes") === "toutes";
  // The selected brand stays visible, even when it is not among the largest.
  const shown = expanded
    ? rows
    : rows.filter(
        (r, i) =>
          i < VISIBLE || (grouping === "marque" && r.name === brand?.name),
      );
  const drawn = shown.filter((r) => r.median_eur !== null);
  const statistic = brand ?? scope.statistic;
  const nature = priceType(scope.price_type);
  const asOf = date(scope.statistic.last_observed_on ?? scope.statistic.as_of);
  const name = grouping === "marque" ? undefined : group;
  const source = `Source : ${provider(scope.source_id)}, ${nature.toLowerCase()}. Dernière donnée du ${asOf}, prix des ${scope.statistic.window_days} derniers jours.`;

  return (
    <section aria-labelledby="perimetre">
      <h2 id="perimetre" className="part">
        Un périmètre à la fois
      </h2>
      <div className="tabs" role="group" aria-label="Source et nature du prix">
        {all.map((s) => (
          <button
            key={s.id}
            type="button"
            aria-pressed={s.id === scope.id}
            onClick={() => change({ perimetre: s.id, groupe: "", lignes: "" })}
          >
            {priceType(s.price_type)}
            <small>
              {provider(s.source_id)}, {number(s.statistic.listings)}
            </small>
          </button>
        ))}
      </div>
      <div className="filters slim">
        <label>
          Marque
          <select
            value={brand?.name ?? ""}
            onChange={(e) => change({ marque: e.target.value })}
          >
            <option value="">Toutes les marques</option>
            {rowsBy
              .marque!.toSorted((a, b) => a.name.localeCompare(b.name, "fr"))
              .map((r) => (
                <option key={r.name} value={r.name}>
                  {r.name} ({r.listings})
                </option>
              ))}
          </select>
        </label>
        {Object.keys(rowsBy).length > 1 && (
          <label>
            Répartir par
            <select
              value={grouping}
              onChange={(e) =>
                change({
                  groupe: e.target.value === "marque" ? "" : e.target.value,
                })
              }
            >
              {(Object.keys(rowsBy) as Grouping[]).map((key) => (
                <option key={key} value={key}>
                  {GROUPINGS[key]}
                </option>
              ))}
            </select>
          </label>
        )}
      </div>
      {isAuction(scope.price_type) && (
        <Notice kind="warning">
          Ventes sélectionnées à partir de 250 000 dollars. Elles ne
          représentent ni le marché général, ni l’occasion courante.
        </Notice>
      )}
      <div className="analysisGrid">
        <Figure
          number={1}
          topic={`Euros, ${nature.toLowerCase()}`}
          title={`Distribution par ${GROUPINGS[grouping].toLowerCase()}`}
          source={source}
          note="La bande va du premier au troisième quartile : la moitié centrale des prix. Seuls les groupes d’au moins cinq montres sont tracés. L’échelle change avec le périmètre."
        >
          {drawn.length ? (
            <Intervals
              rows={drawn}
              label={GROUPINGS[grouping]}
              name={name}
              selected={grouping === "marque" ? brand?.name : undefined}
              onSelect={
                grouping === "marque"
                  ? (value) => change({ marque: value })
                  : undefined
              }
            />
          ) : (
            <Notice>Donnée indisponible : aucun groupe de cinq montres.</Notice>
          )}
          {rows.length > VISIBLE && (
            <button
              type="button"
              className="inline"
              onClick={() => change({ lignes: expanded ? "" : "toutes" })}
            >
              {expanded
                ? `Limiter aux ${VISIBLE} premières lignes`
                : `Afficher les ${rows.length} lignes`}
            </button>
          )}
        </Figure>
        <aside className="readout" aria-label="Lecture du périmètre">
          <p className="kicker">{nature}</p>
          <h3>{brand?.name ?? provider(scope.source_id)}</h3>
          <p>{typeset(limits)}</p>
          <p className="measure">
            <strong>{number(statistic.listings)}</strong>{" "}
            {statistic.listings > 1 ? "montres" : "montre"}
          </p>
          {statistic.median_eur === null ? (
            <Notice>
              Moins de cinq montres : aucune statistique n’est publiée.
            </Notice>
          ) : (
            <>
              <p className="measure">
                <strong>{euros(statistic.median_eur)}</strong> de médiane
              </p>
              <p>
                La moitié centrale des prix se situe entre{" "}
                {euros(statistic.q1_eur)} et {euros(statistic.q3_eur)}.
                {statistic.dispersion !== null &&
                  ` Cet intervalle vaut ${percent(statistic.dispersion, { decimals: 0 })} de la médiane.`}
              </p>
            </>
          )}
          <Variation
            label="7 jours"
            value={statistic.change_7d}
            count={statistic.change_7d_listings}
          />
          <Variation
            label="30 jours"
            value={statistic.change_30d}
            count={statistic.change_30d_listings}
          />
        </aside>
      </div>
      <Table
        caption={`Prix en euros, ${provider(scope.source_id)}, ${nature.toLowerCase()}`}
        head={[
          GROUPINGS[grouping],
          "Effectif",
          "Minimum",
          "Q1",
          "Médiane",
          "Q3",
          "Maximum",
        ]}
      >
        {shown.map((r) => (
          <tr
            key={r.name}
            className={
              grouping === "marque" && r.name === brand?.name
                ? "current"
                : undefined
            }
          >
            <th scope="row">{name ? name(r.name) : r.name}</th>
            <td>{number(r.listings)}</td>
            {r.median_eur === null ? (
              <td colSpan={5}>Effectif insuffisant</td>
            ) : (
              <>
                <td>{euros(r.min_eur)}</td>
                <td>{euros(r.q1_eur)}</td>
                <td>{euros(r.median_eur)}</td>
                <td>{euros(r.q3_eur)}</td>
                <td>{euros(r.max_eur)}</td>
              </>
            )}
          </tr>
        ))}
      </Table>
      <div className="pair">
        <Verified
          {...{ scope, watches, brand: brand?.name, nature, provider }}
        />
        <Evolution
          {...{ scope, history, brand: brand?.name, nature, provider }}
        />
      </div>
    </section>
  );
}

function Variation({
  label,
  value,
  count,
}: {
  label: string;
  value: number | null;
  count: number;
}) {
  if (value === null) return null;
  return (
    <p>
      Variation à {label} : <strong>{percent(value, { signed: true })}</strong>,
      sur {plural(count, "montre suivie", "montres suivies")}.
    </p>
  );
}

/** Individual prices are only published for the verified catalogue: this figure says so in its title. */
function Verified({
  scope,
  watches,
  brand,
  nature,
  provider,
}: {
  scope: Scope;
  watches: Watch[];
  brand?: string;
  nature: string;
  provider: (id: string) => string;
}) {
  const kept = watches.filter((w) => !brand || w.brand === brand);
  const prices = kept.flatMap((w) =>
    w.prices
      .filter(
        (p) =>
          p.source_id === scope.source_id && p.price_type === scope.price_type,
      )
      .map((p) => p.price_eur),
  );
  const perimeter = brand ? `, marque ${brand}` : "";
  return (
    <Figure
      number={2}
      topic="Références par tranche"
      title="Prix des références vérifiées"
      source={`Source : ${provider(scope.source_id)}, ${nature.toLowerCase()}. ${plural(prices.length, "prix", "prix")} du catalogue vérifié${perimeter}.`}
    >
      {prices.length >= MIN_HISTOGRAM ? (
        <Histogram
          bins={histogram(prices)}
          median={quantile(prices, 0.5)!}
          unit="Nombre de références"
        />
      ) : (
        <Notice>
          <p>
            {!isNewWatchPrice(scope.price_type)
              ? "Aucune vente relevée ne concerne une référence du catalogue vérifié."
              : brand && !kept.length
                ? `${brand} ne figure pas dans le catalogue vérifié : seuls ses agrégats sont publiés.`
                : prices.length
                  ? `${plural(prices.length, "prix disponible", "prix disponibles")} : il en faut ${MIN_HISTOGRAM} pour qu’une répartition par tranche soit lisible.`
                  : "Aucun prix de cette source pour les références retenues."}
          </p>
          {prices.length > 0 && (
            <Link
              to={`/explorer?prix=${scope.price_type}${brand ? `&marque=${encodeURIComponent(brand)}` : ""}`}
            >
              Voir ces références
            </Link>
          )}
        </Notice>
      )}
    </Figure>
  );
}

function Evolution({
  scope,
  history,
  brand,
  nature,
  provider,
}: {
  scope: Scope;
  history: PriceHistory;
  brand?: string;
  nature: string;
  provider: (id: string) => string;
}) {
  const [params, setParams] = useSearchParams();
  const inScope = (s: { source_id: string; price_type: string }) =>
    s.source_id === scope.source_id && s.price_type === scope.price_type;
  const series = history.data.series.find(
    (s) => inScope(s) && s.brand === (brand ?? null),
  );
  const points = (series?.points ?? []).flatMap((p): Point[] =>
    p.median_eur === null
      ? []
      : [{ day: p.day, value: p.median_eur, count: p.listings }],
  );
  const choices = periods(points);
  const wanted = Number(params.get("periode")) || null;
  const period = choices.includes(wanted) ? wanted : null;
  const index = brand ? undefined : history.data.constant_indexes.find(inScope);
  const indexPoints = (index?.points ?? []).map((p): Point => ({
    day: p.day,
    value: p.value,
  }));
  return (
    <Figure
      number={3}
      topic="Médiane et indice"
      title="Évolution dans le temps"
      source={`Source : ${provider(scope.source_id)}, ${nature.toLowerCase()}. Une médiane peut varier parce que l’assortiment change, sans qu’aucun prix ait bougé.`}
    >
      {isMedianSeriesReadable(points) ? (
        <>
          {choices.length > 1 && (
            <label className="period">
              Période
              <select
                value={period ?? ""}
                onChange={(e) => {
                  const next = new URLSearchParams(params);
                  if (e.target.value) next.set("periode", e.target.value);
                  else next.delete("periode");
                  setParams(next, { replace: true, preventScrollReset: true });
                }}
              >
                {choices.map((days) => (
                  <option key={days ?? "tout"} value={days ?? ""}>
                    {days ? `${days} derniers jours` : "Tout l’historique"}
                  </option>
                ))}
              </select>
            </label>
          )}
          <TimeSeries
            points={since(points, period)}
            format={euros}
            label={`Médiane, ${brand ?? provider(scope.source_id)}`}
            countLabel="Montres"
          />
        </>
      ) : (
        <Notice>
          <p>Historique insuffisant pour tracer une évolution.</p>
          <p className="note">
            {points.length
              ? `${plural(points.length, "date disponible", "dates disponibles")}, depuis le ${date(points[0]!.day)}. `
              : "Aucune médiane datée dans ce périmètre. "}
            Une courbe demande {MIN_MEDIAN_DATES} dates sur {MIN_HISTORY_DAYS}{" "}
            jours.
          </p>
        </Notice>
      )}
      {index &&
        (indexPoints.length > 1 && index.status !== "insufficient_data" ? (
          <TimeSeries
            points={indexPoints}
            format={(v) => number(v, 1)}
            label={`Indice à composition constante, base 100, ${plural(index.panel, "référence suivie", "références suivies")}`}
          />
        ) : (
          <Notice>
            <p>Indice à composition constante : non publié.</p>
            {index.reasons.length > 0 && (
              <p className="note">
                Conditions manquantes : {index.reasons.map(typeset).join(", ")}.
              </p>
            )}
          </Notice>
        ))}
    </Figure>
  );
}

/** Medians that a third party publishes on pre-owned watches. They enter no statistic of the other sections. */
function PreOwned({
  params,
  change,
  manifest,
  provider,
}: {
  params: URLSearchParams;
  change: (values: Record<string, string>) => void;
  manifest: Manifest;
  provider: (id: string) => string;
}) {
  const resource = useResources(["exports/second_hand_market"]);
  if (resource.state !== "ready")
    return (
      <Notice kind={resource.state === "error" ? "warning" : "waiting"}>
        {resource.state === "error"
          ? "Les prix demandés d’occasion n’ont pas pu être lus."
          : "Lecture des prix demandés d’occasion."}
      </Notice>
    );
  const [{ data, warning }] = resource.data;
  const ranked = data.references.toSorted(
    (a, b) => b.listings_located - a.listings_located,
  );
  const chosen =
    ranked.find((r) => r.reference === params.get("occasion")) ?? ranked[0]!;
  const models = [...new Set(ranked.map((r) => r.model))].toSorted((a, b) =>
    a.localeCompare(b, "fr"),
  );
  const expanded = params.get("references") === "toutes";
  const shown = expanded
    ? ranked
    : ranked.filter((r, i) => i < VISIBLE || r === chosen);
  const { second_hand } = manifest;
  return (
    <section aria-labelledby="occasion">
      <h2 id="occasion" className="part">
        L’occasion, par ses prix demandés
      </h2>
      <p className="intro">
        {plural(ranked.length, "référence")} {second_hand!.brands.join(", ")},
        dont {plural(ranked.filter((r) => r.watch_id).length, "vérifiée")} par
        CADRAN. {provider(chosen.source_id)} calcule ces médianes à partir des
        annonces de marchands ; elles sont reprises sans modification.
      </p>
      <Notice kind="warning">{typeset(warning)}</Notice>
      <div className="filters slim">
        <label>
          Référence d’occasion
          <select
            value={chosen.reference}
            onChange={(e) => change({ occasion: e.target.value })}
          >
            {models.map((model) => (
              <optgroup key={model} label={model}>
                {ranked
                  .filter((r) => r.model === model)
                  .toSorted((a, b) => a.reference.localeCompare(b.reference))
                  .map((r) => (
                    <option key={r.reference} value={r.reference}>
                      {r.reference}
                    </option>
                  ))}
              </optgroup>
            ))}
          </select>
        </label>
      </div>
      <div className="pair">
        <AreasFigure
          median={chosen}
          figure={4}
          provider={provider(chosen.source_id)}
        />
        <div>
          <Table
            caption="Médianes des prix demandés, tous pays, en euros"
            head={["Référence", "Modèle", "Annonces", "Pays", "Médiane"]}
          >
            {shown.map((r) => (
              <tr
                key={r.reference}
                className={r === chosen ? "current" : undefined}
              >
                <th scope="row">
                  {r.watch_id ? (
                    <Link to={`/montres/${r.watch_id}`}>{r.reference}</Link>
                  ) : (
                    r.reference
                  )}
                </th>
                <td>{r.model}</td>
                <td>{number(r.listings_located)}</td>
                <td>{number(r.areas.length)}</td>
                <td>{inEuros(r, r.currency)}</td>
              </tr>
            ))}
          </Table>
          {ranked.length > VISIBLE && (
            <button
              type="button"
              className="inline"
              onClick={() => change({ references: expanded ? "" : "toutes" })}
            >
              {expanded
                ? `Limiter aux ${VISIBLE} références les plus proposées`
                : `Afficher les ${ranked.length} références`}
            </button>
          )}
          <p className="note">
            Une référence avec un lien a une fiche dans le catalogue vérifié.
          </p>
        </div>
      </div>
    </section>
  );
}

const share = (value: number | undefined) =>
  value === undefined ? "–" : percent(value, { decimals: 0 });

const VERDICTS: Record<string, string> = {
  gtin_conflict: "codes-barres contradictoires",
  diameter_conflict: "diamètres différents",
};

/** What the sources share and what they leave out. Independent from the perimeter chosen above. */
function Between({
  comparison,
  coverage,
  watches,
  manifest,
  provider,
  first,
}: {
  comparison: PriceComparison;
  coverage: SourceCoverage;
  watches: Watch[];
  manifest: Manifest;
  provider: (id: string) => string;
  /** Number of the first figure. */
  first: number;
}) {
  const { references, pairs: summaries } = comparison.data;
  const pairs = references.flatMap((r) => {
    const list = r.prices.find((p) => p.price_type === "retail_list");
    const offer = r.prices.find((p) => p.price_type === "retail_offer");
    return r.verdict === "comparable" && list && offer && r.gap_ratio !== null
      ? [
          {
            name: `${r.brand} ${r.reference}`,
            list: list.price_eur,
            offer: offer.price_eur,
            gap: r.gap_ratio,
          },
        ]
      : [];
  });
  const refused = references.filter((r) => r.verdict !== "comparable");
  const reasons = Object.entries(VERDICTS)
    .map(
      ([verdict, label]) =>
        [refused.filter((r) => r.verdict === verdict).length, label] as const,
    )
    .filter(([count]) => count > 0)
    .map(([count, label]) => `${label} (${count})`);
  const median = summaries[0]?.median_gap_ratio;
  // Brands whose only readings are medians of pre-owned watches.
  const preOwnedOnly = brandsOf(watches).filter((name) => {
    const types = watches
      .filter((w) => w.brand === name)
      .flatMap((w) => readingsOf(w).map((r) => r.price_type));
    return types.length > 0 && types.every((type) => type === SECOND_HAND);
  });
  return (
    <section aria-labelledby="entre">
      <h2 id="entre" className="part">
        D’une source à l’autre
      </h2>
      <div className="pair">
        <Figure
          number={first}
          topic="Montres neuves, en euros"
          title={`${plural(pairs.length, "référence comparable", "références comparables")}`}
          source={`${summaries[0] ? `Sources : ${summaries[0].sources.map(provider).join(" et ")}` : "Catalogue CADRAN"}, relevé du ${date(comparison.data_as_of ?? manifest.data_as_of)}.`}
          note={
            refused.length > 0
              ? `${plural(refused.length, "autre paire écartée", "autres paires écartées")} : ${reasons.join(", ")}.`
              : undefined
          }
        >
          {pairs.length ? (
            <>
              <Pairs pairs={pairs} />
              {median !== null && median !== undefined && (
                <p>
                  Écart médian de {percent(median, { signed: true })} entre le
                  prix affiché et le prix conseillé. Ces deux prix concernent
                  une montre neuve : ce n’est pas une décote d’occasion.
                </p>
              )}
            </>
          ) : (
            <Notice>
              Aucune référence n’a deux prix comparables dans ce relevé.
            </Notice>
          )}
        </Figure>
        <Figure
          number={first + 1}
          topic="Catalogue vérifié"
          title="Quelles marques ont un prix&#8239;?"
          source={`Catalogue CADRAN, ${plural(watches.length, "référence vérifiée", "références vérifiées")}, relevé du ${date(manifest.data_as_of)}.`}
          note={`Une référence sans prix reste au catalogue : aucune source autorisée ne la couvre.${preOwnedOnly.length ? ` Occasion seulement : ${preOwnedOnly.join(", ")}.` : ""}`}
        >
          <Shares
            label="Marque"
            legend={["Avec prix", "Sans prix"]}
            rows={brandsOf(watches)
              .map((name) => {
                const own = watches.filter((w) => w.brand === name);
                return {
                  name,
                  total: own.length,
                  filled: own.filter((w) => readingsOf(w).length).length,
                };
              })
              .toSorted((a, b) => b.total - a.total)}
          />
          <TextLink to="/explorer?prix=none">
            Voir les références sans prix
          </TextLink>
        </Figure>
      </div>
      <Table
        caption="Couverture par source"
        head={[
          "Source",
          "Montres",
          "Marques",
          "Références",
          "Au catalogue",
          "Code-barres connu",
          "Diamètre connu",
          "Dernier relevé",
        ]}
      >
        {coverage.data.sources.map((s) => (
          <tr key={s.source_id}>
            <th scope="row">{provider(s.source_id)}</th>
            <td>{number(s.watches)}</td>
            <td>{number(s.brands)}</td>
            <td>{number(s.references)}</td>
            <td>{number(s.catalog_references)}</td>
            <td>{share(s.filled.gtin)}</td>
            <td>{share(s.filled.case_diameter_mm)}</td>
            <td>{date(s.last_day)}</td>
          </tr>
        ))}
      </Table>
      <p className="note">
        {coverage.data.overlaps
          .filter((o) => o.references > 0)
          .map(
            (o) =>
              `${o.sources.map(provider).join(" et ")} partagent ${plural(o.references, "référence")} et ${plural(o.brands, "marque")}.`,
          )
          .join(" ")}{" "}
        {coverage.warning}
      </p>
    </section>
  );
}
