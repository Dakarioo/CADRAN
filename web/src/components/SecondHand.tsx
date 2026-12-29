import { Areas } from "../charts/Areas";
import { Figure, Table, Values } from "../charts/Figure";
import { TimeSeries } from "../charts/TimeSeries";
import { group } from "../data/labels";
import {
  isMedianSeriesReadable,
  MIN_HISTORY_DAYS,
  MIN_MEDIAN_DATES,
  MONTHLY_GAP_DAYS,
} from "../features/history";
import type { SecondHandReference } from "../types/exports";
import { date, euros, number, percent, plural } from "../utils/format";
import { Notice } from "./States";

type Amount = { amount: number; amount_eur: number | null };

/** In whole euros, or in the currency of the publisher when no exchange rate was known on that day. */
export const inEuros = ({ amount, amount_eur }: Amount, currency: string) =>
  amount_eur === null
    ? `${number(amount)}\u00a0${currency}`
    : euros(Math.round(amount_eur));

/** Asking prices of one pre-owned reference, country by country, as its publisher computed them. */
export function AreasFigure({
  median,
  figure,
  provider,
}: {
  median: SecondHandReference;
  figure: number;
  provider: string;
}) {
  const { areas, currency } = median;
  return (
    <Figure
      number={figure}
      topic="Prix demandés, occasion"
      title={`${median.model} ${median.reference}, pays par pays`}
      source={`Source : ${provider}, édition du ${date(median.snapshot_on)}. ${plural(median.listings_located, "annonce localisée", "annonces localisées")} dans ${plural(areas.length, "pays", "pays")}.`}
      note="Un pays n’est tracé qu’à partir de cinq annonces. L’état, la boîte et les papiers varient d’une montre à l’autre."
    >
      <p>
        Médiane de tous les pays : <strong>{inEuros(median, currency)}</strong>.
        Un pays à droite de l’axe demande plus, à gauche il demande moins.
      </p>
      <Areas areas={areas} format={(a) => inEuros(a, currency)} />
      <Values>
        <Table
          caption={`${median.brand} ${median.reference}, prix demandés par pays`}
          head={[
            "Pays des vendeurs",
            "Annonces",
            "Vendeurs",
            "Médiane",
            `Médiane, ${currency}`,
            "Écart",
          ]}
        >
          {areas.map((a) => (
            <tr key={a.area}>
              <th scope="row">{group(a.area)}</th>
              <td>{number(a.listings)}</td>
              <td>{number(a.sellers)}</td>
              <td>{inEuros(a, currency)}</td>
              <td>{number(a.amount)}</td>
              <td>{percent(a.gap_ratio, { signed: true })}</td>
            </tr>
          ))}
        </Table>
      </Values>
    </Figure>
  );
}

/** Dates side by side. A curve waits for as many dates as any other median of the site. */
export function EditionsFigure({
  median,
  figure,
  provider,
}: {
  median: SecondHandReference;
  figure: number;
  provider: string;
}) {
  const { currency, history } = median;
  // In the currency of the publisher: the exchange rate must not look like a change of price.
  const points = history.map((h) => ({ day: h.snapshot_on, value: h.amount }));
  const format = (value: number) => `${number(value, 0)}\u00a0${currency}`;
  return (
    <Figure
      number={figure}
      topic="Prix demandés, occasion"
      title="D’une édition à l’autre"
      source={`Source : ${provider}. Montants dans la devise de la source.`}
      note="Les annonces changent d’une édition à l’autre : un écart entre deux dates ne prouve pas que les prix ont bougé."
    >
      {isMedianSeriesReadable(points) ? (
        <TimeSeries
          points={points}
          format={format}
          label={`Médiane demandée, ${median.reference}`}
          maxGap={MONTHLY_GAP_DAYS}
        />
      ) : (
        <>
          <Table
            caption={`Médiane demandée, ${median.reference}`}
            head={["Édition", "Médiane", "Au taux du jour"]}
          >
            {history.map((h) => (
              <tr key={h.snapshot_on}>
                <th scope="row">{date(h.snapshot_on)}</th>
                <td>{format(h.amount)}</td>
                <td>{inEuros(h, currency)}</td>
              </tr>
            ))}
          </Table>
          <Notice>
            Historique insuffisant pour présenter une évolution fiable. Une
            courbe demande {MIN_MEDIAN_DATES} éditions sur {MIN_HISTORY_DAYS}{" "}
            jours.
          </Notice>
        </>
      )}
    </Figure>
  );
}
