import { Link } from "react-router";
import { External, TextLink } from "../components/Links";
import { Notice, Pending } from "../components/States";
import { Stamp } from "../components/Brand";
import { AreasFigure, EditionsFigure, inEuros } from "../components/SecondHand";
import { CompareButton } from "../components/WatchRow";
import { Figure } from "../charts/Figure";
import { TimeSeries } from "../charts/TimeSeries";
import {
  material,
  movement,
  NEW_WATCH_TYPES,
  priceType,
  typeset,
} from "../data/labels";
import { useResources } from "../data/store";
import { readingsOf } from "../features/catalogue";
import {
  isPriceSeriesReadable,
  MIN_HISTORY_DAYS,
  type Point,
} from "../features/history";
import type { Manifest, Watch, WatchDetail } from "../types/site";
import { date, euros, number, percent, plural } from "../utils/format";

const providerOf = (manifest: Manifest, id: string) =>
  manifest.sources.find((s) => s.source_id === id)?.provider ?? id;

/** Diameter drawing of Phase 04A. It shows a dimension, never the look of the watch. */
function Calibre({ value }: { value: number }) {
  return (
    <figure className="calibre">
      <svg
        viewBox="0 0 300 254"
        fill="none"
        stroke="currentColor"
        aria-hidden="true"
      >
        <circle cx="150" cy="112" r="95" strokeWidth=".8" />
        <circle cx="150" cy="112" r="82" strokeWidth=".5" />
        {Array.from({ length: 120 }, (_, i) => (
          <path
            // oxlint-disable-next-line react/no-array-index-key
            key={i}
            d={
              i % 10 === 0
                ? "M150 19v13"
                : i % 2 === 0
                  ? "M150 19v8"
                  : "M150 19v4"
            }
            strokeWidth={i % 10 === 0 ? 2 : 0.6}
            transform={`rotate(${i * 3} 150 112)`}
          />
        ))}
        <path
          d="M150 4v215M40 112h220"
          strokeDasharray="4 5"
          strokeWidth=".5"
        />
        <path
          d="M55 112v122m190-122v122M55 228h190M55 228l9-3v6zM245 228l-9-3v6z"
          strokeWidth=".8"
        />
        <circle cx="150" cy="112" r="4" />
        <path d="M150 103v18m-9-9h18" />
      </svg>
      <figcaption>Ø {`${number(value)}\u00a0mm`}</figcaption>
      <small>Schéma de diamètre, hors échelle</small>
    </figure>
  );
}

const FACTS: [
  label: string,
  missing: string,
  read: (w: Watch) => string | null,
][] = [
  ["Collection", "collection", (w) => w.collection || null],
  [
    "Mouvement",
    "mouvement",
    (w) => w.movement_type && movement(w.movement_type),
  ],
  [
    "Diamètre",
    "diamètre",
    (w) =>
      w.case_diameter_mm === null
        ? null
        : `${number(w.case_diameter_mm)}\u00a0mm`,
  ],
  [
    "Matériau du boîtier",
    "matériau",
    (w) => w.case_material && material(w.case_material),
  ],
  [
    "Étanchéité",
    "étanchéité",
    (w) =>
      w.water_resistance_m === null
        ? null
        : `${number(w.water_resistance_m)}\u00a0m`,
  ],
  [
    "Année de lancement",
    "année de lancement",
    (w) => (w.release_year === null ? null : String(w.release_year)),
  ],
];

export default function WatchPage({ id }: { id: string }) {
  const resource = useResources(["manifest", `montres/${id}`]);
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, { watch }] = resource.data;
  const known = FACTS.flatMap(([label, , read]) => {
    const value = read(watch);
    return value === null ? [] : [{ label, value }];
  });
  const missing = FACTS.flatMap(([, name, read]) =>
    read(watch) === null ? [name] : [],
  );

  return (
    <article className="wrap page">
      <nav className="crumbs" aria-label="Fil d’Ariane">
        <ol>
          <li>
            <Link to="/explorer">Explorer</Link>
          </li>
          <li>
            <Link to={`/explorer?marque=${encodeURIComponent(watch.brand)}`}>
              {watch.brand}
            </Link>
          </li>
          <li aria-current="page">{watch.reference}</li>
        </ol>
      </nav>
      <div
        className={watch.case_diameter_mm === null ? "detail alone" : "detail"}
      >
        <div>
          <p className="kicker">
            {watch.brand} · Réf. {watch.reference}
          </p>
          <h1>{watch.model}</h1>
          <dl className="facts">
            {known.map(({ label, value }) => (
              <div key={label}>
                <dt>{label}</dt>
                <dd>{value}</dd>
              </div>
            ))}
          </dl>
          {missing.length > 0 && (
            <p className="note">Non renseigné : {missing.join(", ")}.</p>
          )}
          <p className="note">
            <strong className="verified">Référence vérifiée</strong> le{" "}
            {date(watch.source_verified_at)},{" "}
            {watch.verification_method === "official_page"
              ? "sur la page de la marque."
              : "à partir d’un extrait indexé de la page de la marque."}{" "}
            <External href={watch.source_url}>Page de la marque</External>
          </p>
          <div className="actions">
            <CompareButton watch={watch} long />
          </div>
        </div>
        {watch.case_diameter_mm !== null && (
          <Calibre value={watch.case_diameter_mm} />
        )}
      </div>
      <Prices watch={watch} manifest={manifest} />
      {watch.second_hand_market && (
        <section className="pair">
          <AreasFigure
            median={watch.second_hand_market}
            figure={1}
            provider={providerOf(manifest, watch.second_hand_market.source_id)}
          />
          <EditionsFigure
            median={watch.second_hand_market}
            figure={2}
            provider={providerOf(manifest, watch.second_hand_market.source_id)}
          />
        </section>
      )}
      {(watch.history.length > 0 || !watch.second_hand_market) && (
        <History
          watch={watch}
          manifest={manifest}
          first={watch.second_hand_market ? 3 : 1}
        />
      )}
      <section className="provenance">
        <h2>Provenance</h2>
        <p>
          Les caractéristiques viennent de la marque. Chaque prix vient de la
          source nommée à côté de lui, avec sa date. CADRAN ne modifie aucun
          montant et n’en déduit aucune valeur.
        </p>
        <ul>
          {manifest.sources
            .filter((s) =>
              readingsOf(watch).some((p) => p.source_id === s.source_id),
            )
            .map((s) => (
              <li key={s.source_id}>
                {s.attribution}. {typeset(s.coverage_limits)}
              </li>
            ))}
        </ul>
        <TextLink to="/methodologie">Lire la méthodologie</TextLink>
      </section>
    </article>
  );
}

function Prices({
  watch,
  manifest,
}: {
  watch: WatchDetail;
  manifest: Manifest;
}) {
  const provider = (id: string) => providerOf(manifest, id);
  const { comparison, second_hand_market: median } = watch;
  return (
    <section>
      <div className="sectionTitle">
        <h2>Prix relevés</h2>
        <Stamp day={manifest.data_as_of} />
      </div>
      <div className="prices">
        {NEW_WATCH_TYPES.map((type) => {
          const found = watch.prices.filter((p) => p.price_type === type);
          return (
            <article key={type}>
              <h3 className="kicker">{priceType(type)}, neuf</h3>
              {found.length ? (
                found.map((price) => (
                  <div key={price.source_id}>
                    <p className="amount">{euros(price.price_eur)}</p>
                    {price.currency !== "EUR" && (
                      <p className="note">
                        {number(price.amount)} {price.currency} convertis au
                        taux de la Banque centrale européenne
                      </p>
                    )}
                    {price.url ? (
                      <External href={price.url}>
                        {provider(price.source_id)}
                      </External>
                    ) : (
                      provider(price.source_id)
                    )}
                    <p className="note">
                      Relevé le {date(price.observed_on)}.{" "}
                      {price.price_dated_on
                        ? `Prix daté du ${date(price.price_dated_on)} par la source.`
                        : "La source ne date pas ce prix."}
                    </p>
                  </div>
                ))
              ) : (
                <>
                  <p className="amount absent">Indisponible</p>
                  <p className="note">
                    Aucune source autorisée ne donne ce prix pour cette
                    référence.
                  </p>
                </>
              )}
            </article>
          );
        })}
        <article>
          <h3 className="kicker">Prix demandé, occasion</h3>
          {median ? (
            <>
              <p className="amount">{inEuros(median, median.currency)}</p>
              {median.fx_rate_date && (
                <p className="note">
                  {number(median.amount)} {median.currency} convertis au taux de
                  la Banque centrale européenne
                </p>
              )}
              <External
                href={
                  manifest.sources.find(
                    (s) => s.source_id === median.source_id,
                  )!.terms_url
                }
              >
                {provider(median.source_id)}
              </External>
              <p className="note">
                Médiane calculée par la source le {date(median.snapshot_on)},
                sur au moins {plural(median.listings_located, "annonce")} de
                marchands. Ce n’est ni une vente, ni une cote.
              </p>
            </>
          ) : (
            <>
              <p className="amount absent">Indisponible</p>
              <p className="note">
                {manifest.second_hand?.brands.includes(watch.brand)
                  ? "Cette référence n’est pas dans la dernière édition de la source."
                  : "Aucune source autorisée ne couvre l’occasion pour cette référence."}
              </p>
            </>
          )}
        </article>
      </div>
      <p className="note">
        Enchères : les ventes relevées, d’au moins 250 000 dollars, ne
        concernent aucune référence du catalogue vérifié.
      </p>
      {comparison?.verdict === "comparable" &&
        comparison.gap_ratio !== null && (
          <p className="gap">
            Le commerçant affiche {euros(Math.abs(comparison.gap_eur!))} de{" "}
            {comparison.gap_ratio < 0 ? "moins" : "plus"} que le tarif
            conseillé, soit {percent(comparison.gap_ratio, { signed: true })}.
            Il s’agit de deux prix du neuf : cet écart ne mesure aucune décote
            d’occasion.
          </p>
        )}
      {comparison && comparison.verdict !== "comparable" && (
        <Notice kind="warning">
          Les deux prix ne sont pas comparés :{" "}
          {comparison.verdict === "gtin_conflict"
            ? "les codes-barres donnés par les deux sources se contredisent."
            : "les deux sources donnent des diamètres différents."}
        </Notice>
      )}
    </section>
  );
}

function History({
  watch,
  manifest,
  first,
}: {
  watch: WatchDetail;
  manifest: Manifest;
  first: number;
}) {
  const series = watch.history.map((h) => ({
    ...h,
    points: h.points.map((p): Point => ({
      day: p.observed_on,
      value: p.amount,
    })),
  }));
  const readable = series.filter((s) => isPriceSeriesReadable(s.points));
  const provider = (id: string) => providerOf(manifest, id);
  return (
    <section className="history">
      {readable.length ? (
        readable.map((s, i) => (
          <Figure
            key={`${s.source_id} ${s.price_type}`}
            number={first + i}
            topic={`${s.currency}, ${priceType(s.price_type).toLowerCase()}`}
            title="Évolution du prix"
            source={`Source : ${provider(s.source_id)}. Premier relevé, chaque changement constaté, dernier relevé.`}
          >
            <TimeSeries
              stepped
              label={priceType(s.price_type)}
              points={s.points}
              format={(v) =>
                s.currency === "EUR" ? euros(v) : `${number(v)} ${s.currency}`
              }
            />
          </Figure>
        ))
      ) : (
        <>
          <h2>Historique</h2>
          <Notice>
            <p>Historique insuffisant pour présenter une évolution fiable.</p>
            {series.map((s) => (
              <p key={`${s.source_id} ${s.price_type}`} className="note">
                {priceType(s.price_type)} : {describe(s.points)}
              </p>
            ))}
            <p className="note">
              Une courbe demande au moins {MIN_HISTORY_DAYS} jours de recul.
            </p>
          </Notice>
        </>
      )}
    </section>
  );
}

function describe(points: Point[]): string {
  const [first, last] = [points[0]!, points.at(-1)!];
  if (first.day === last.day) return `un seul relevé, le ${date(first.day)}.`;
  const changes = new Set(points.map((p) => p.value)).size - 1;
  return `suivi du ${date(first.day)} au ${date(last.day)}, ${changes ? plural(changes, "changement constaté", "changements constatés") : "sans changement"}.`;
}
