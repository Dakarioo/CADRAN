import { Link } from "react-router";
import { TextLink } from "../components/Links";
import { Stamp } from "../components/Brand";
import { Pending } from "../components/States";
import { WatchRow } from "../components/WatchRow";
import { Figure } from "../charts/Figure";
import { Intervals } from "../charts/Intervals";
import { useResources } from "../data/store";
import { brandsOf, featured, priceOf } from "../features/catalogue";
import { groupings, isAuction, scopes } from "../features/market";
import { date, euros, number, plural } from "../utils/format";

const STEPS = [
  [
    "Collecter",
    "Fichiers ouverts, lus chaque jour ou selon le rythme de la source.",
  ],
  [
    "Contrôler",
    "Prix, devise, nature de l’objet : une ligne douteuse est écartée et comptée.",
  ],
  [
    "Rapprocher",
    "Chaque montre est rattachée à une référence, sinon elle reste à part.",
  ],
  [
    "Calculer",
    "Médianes et quartiles, une source et une nature de prix à la fois.",
  ],
  [
    "Publier",
    "Fichiers au format fixe, avec leur date, leur source et leurs limites.",
  ],
] as const;

export default function Home() {
  const resource = useResources([
    "manifest",
    "catalogue",
    "exports/market_overview",
    "exports/brands_summary",
  ]);
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, { watches }, market, brands] = resource.data;
  const { totals } = market.data;
  const all = scopes(market);
  // List prices first. Without them, the prices shown by a dealer.
  const list =
    all.find((s) => s.price_type === "retail_list") ??
    all.find((s) => s.price_type === "retail_offer");
  const auctions = all.filter((s) => isAuction(s.price_type));
  const auctionCount = auctions.reduce(
    (sum, s) => sum + s.statistic.listings,
    0,
  );
  const sources =
    new Set(all.map((s) => s.source_id)).size + (manifest.second_hand ? 1 : 0);
  const priced = watches.filter((w) => w.prices.length).length;
  const chosen = featured(watches);
  const example = chosen.find(
    (w) => priceOf(w, "retail_list") && priceOf(w, "retail_offer"),
  );
  const provider = (id: string) =>
    manifest.sources.find((s) => s.source_id === id)?.provider ?? id;

  return (
    <div className="wrap">
      <section className="journal">
        <div className="story">
          <p className="kicker">Prix et références horlogères</p>
          <h1>Observer les montres. Comprendre les prix.</h1>
          <p className="lead">
            CADRAN relève des prix de montres dans des sources ouvertes, vérifie
            les références et publie des statistiques datées. Chaque montant
            garde sa nature et son origine.
          </p>
          <div className="actions">
            <TextLink to="/explorer" primary>
              Explorer les montres
            </TextLink>
            <TextLink to="/marche">Voir le marché</TextLink>
          </div>
        </div>
        {list && list.statistic.median_eur !== null && (
          <div className="exhibit">
            <Figure
              number={1}
              topic="Distribution en euros"
              title={`Que disent les prix ${list.price_type === "retail_list" ? "conseillés" : "affichés"} des montres neuves ?`}
              source={`Source : ${provider(list.source_id)}, relevé du ${date(list.statistic.last_observed_on ?? manifest.data_as_of)}. Les six marques les plus représentées.`}
            >
              <p>
                Sur {number(list.statistic.listings)} montres, la moitié des
                prix se situe entre {euros(list.statistic.q1_eur)} et{" "}
                {euros(list.statistic.q3_eur)}.
              </p>
              <Intervals
                label="Marque"
                rows={groupings(list, market, brands)
                  .marque!.filter((r) => r.median_eur !== null)
                  .slice(0, 6)}
              />
            </Figure>
          </div>
        )}
      </section>

      <section aria-labelledby="donnees">
        <div className="deck">
          <h2 id="donnees">Le marché en données</h2>
          <p>
            {plural(sources, "source ouverte", "sources ouvertes")}, dont aucune
            ne couvre tout le marché. Une référence désigne un modèle précis, un
            prix se rattache à une montre dans une source.
          </p>
        </div>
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
            <dt>Références vérifiées, dont {number(priced)} avec prix neuf</dt>
            <dd>{number(watches.length)}</dd>
          </div>
        </dl>
        <p className="mobileStamp">
          <Stamp day={manifest.data_as_of} />
        </p>
      </section>

      <section className="selection">
        <div className="sectionTitle">
          <h2>Références à explorer</h2>
          <TextLink to="/explorer">Tout le catalogue</TextLink>
        </div>
        <ul className="cards">
          {chosen.map((w) => (
            <WatchRow key={w.watch_id} watch={w} sources={manifest.sources} />
          ))}
        </ul>
      </section>

      <section className="natures" aria-labelledby="natures">
        <h2 id="natures">Trois prix à ne pas confondre</h2>
        <div>
          <article>
            <p className="kicker">Neuf</p>
            <h3>Prix conseillé</h3>
            <p>
              Tarif public annoncé par la marque. Il ne dit pas combien un
              acheteur a payé.
            </p>
            {example && (
              <Example
                name={example.model}
                price={priceOf(example, "retail_list")!.price_eur}
                id={example.watch_id}
              />
            )}
          </article>
          <article>
            <p className="kicker">Neuf</p>
            <h3>Prix affiché</h3>
            <p>
              Montant proposé par un commerçant. L’offre est réelle, la vente
              n’est pas attestée.
            </p>
            {example && (
              <Example
                name={example.model}
                price={priceOf(example, "retail_offer")!.price_eur}
                id={example.watch_id}
              />
            )}
          </article>
          <article>
            <p className="kicker">Vente passée</p>
            <h3>Prix adjugé</h3>
            <p>
              Résultat d’une vente publique. Les frais de l’acheteur sont
              compris, ou parfois non précisés.
            </p>
            {auctionCount > 0 && (
              <p className="example">
                <strong>{number(auctionCount)} résultats</strong> d’au moins 250
                000 dollars
              </p>
            )}
          </article>
        </div>
        <p className="note">
          {manifest.second_hand
            ? `Occasion : CADRAN reprend la médiane des prix demandés pour ${plural(manifest.second_hand.references, "référence")} ${manifest.second_hand.brands.join(", ")}, calculée par ${provider(manifest.second_hand.source_id)}. Ce n’est pas une cote, et aucune source autorisée ne couvre les autres marques.`
            : "CADRAN ne publie aucune cote d’occasion : aucune source autorisée ne couvre aujourd’hui ce marché."}{" "}
          <Link to="/methodologie#limites">
            Ce que CADRAN ne mesure pas encore
          </Link>
        </p>
      </section>

      <section className="chain" aria-labelledby="methode">
        <div className="sectionTitle">
          <h2 id="methode">Du fichier source au graphique</h2>
          <TextLink to="/methodologie">Lire la méthodologie</TextLink>
        </div>
        <ol>
          {STEPS.map(([title, text]) => (
            <li key={title}>
              <h3>{title}</h3>
              <p>{text}</p>
            </li>
          ))}
        </ol>
      </section>

      <section className="brandlist">
        <h2>Les marques du catalogue</h2>
        <ul>
          {brandsOf(watches).map((brand) => (
            <li key={brand}>
              <Link to={`/explorer?marque=${encodeURIComponent(brand)}`}>
                {brand}{" "}
                <small>{watches.filter((w) => w.brand === brand).length}</small>
              </Link>
            </li>
          ))}
        </ul>
      </section>
    </div>
  );
}

function Example({
  name,
  price,
  id,
}: {
  name: string;
  price: number;
  id: string;
}) {
  return (
    <p className="example">
      <strong>{euros(price)}</strong> pour la{" "}
      <Link to={`/montres/${id}`}>{name}</Link>
    </p>
  );
}
