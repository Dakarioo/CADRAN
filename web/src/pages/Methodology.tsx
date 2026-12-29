import type { ReactNode } from "react";
import { REPOSITORY } from "../app/Layout";
import { External } from "../components/Links";
import { Notice, Pending } from "../components/States";
import { Table } from "../charts/Figure";
import { frequency, priceType, SECOND_HAND, typeset } from "../data/labels";
import { useResources } from "../data/store";
import { MIN_HISTORY_DAYS, MIN_MEDIAN_DATES } from "../features/history";
import { brandsOf, readingsOf } from "../features/catalogue";
import { STALE_AFTER_DAYS } from "../features/freshness";
import { scopes } from "../features/market";
import type { PipelineStatus } from "../types/exports";
import type { Manifest } from "../types/site";
import { date, dateTime, number, plural } from "../utils/format";

const LIST = new Intl.ListFormat("fr", { type: "conjunction" });
const SECTIONS = [
  ["demarche", "La démarche"],
  ["sources", "Les sources"],
  ["prix", "Ce qu’est un prix observé"],
  ["collecte", "Collecte et contrôles"],
  ["references", "Références et rapprochement"],
  ["mesures", "Les mesures"],
  ["limites", "Ce que CADRAN ne mesure pas encore"],
  ["dates", "Dates et mises à jour"],
  ["donnees", "Les données publiées"],
  ["projet", "Le projet"],
] as const;

const DEFINITIONS: Record<string, string> = {
  retail_list:
    "Tarif public que la marque recommande pour une montre neuve. Le prix payé peut être différent.",
  retail_offer:
    "Montant demandé par un commerçant pour une montre neuve. L’offre existe, la vente n’est pas attestée.",
  hammer_with_fees:
    "Résultat d’enchère, commission de l’acheteur comprise : ce que l’acheteur a payé hors taxes et transport.",
  auction_result:
    "Résultat d’enchère dont la source ne dit pas s’il inclut les frais. Il reste à part.",
  hammer: "Dernière enchère, avant les frais de l’acheteur.",
  sold: "Transaction conclue hors enchères et confirmée par sa source.",
  asking:
    "Prix demandé par un vendeur pour une montre qui peut être d’occasion.",
  [SECOND_HAND]:
    "Médiane des montants demandés par des marchands pour des montres d’occasion, calculée par la source. Ni vente, ni cote.",
  provider_estimate:
    "Valeur calculée par un tiers. Ce n’est pas une observation.",
};

const ORIGINS: Record<Manifest["origin"]["kind"], string> = {
  daily_run: "Actualisation quotidienne sur GitHub Actions",
  live_site: "Relevé déjà en ligne, repris à l’identique",
  local: "Calcul effectué sur un poste",
  repository: "Instantané versionné dans le dépôt",
};

const PERSISTENCE: Record<
  PipelineStatus["data"]["persistence"]["kind"],
  string
> = {
  temporary_relay: "un relais temporaire de GitHub, effacé après trente jours",
  local_file: "un fichier sur un poste de travail",
  local_server: "un serveur de base de données local",
  remote_server: "une base de données distante",
};

function Section({
  id,
  children,
}: {
  id: (typeof SECTIONS)[number][0];
  children: ReactNode;
}) {
  const index = SECTIONS.findIndex(([key]) => key === id);
  return (
    <section id={id} className="method" aria-labelledby={`${id}-titre`}>
      <h2 id={`${id}-titre`}>
        <span className="mono" aria-hidden="true">
          {String(index + 1).padStart(2, "0")}
        </span>
        {SECTIONS[index]![1]}
      </h2>
      <div>{children}</div>
    </section>
  );
}

export default function Methodology() {
  const resource = useResources([
    "manifest",
    "exports/market_overview",
    "exports/source_coverage",
    "exports/data_freshness",
    "exports/pipeline_status",
    "catalogue",
  ]);
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, market, coverage, freshness, pipeline, { watches }] =
    resource.data;
  const available = scopes(market);
  const provider = (id: string) =>
    manifest.sources.find((s) => s.source_id === id)?.provider ?? id;
  const absent = ["asking", "hammer", "provider_estimate"].filter(
    (type) => !available.some((s) => s.price_type === type),
  );
  const { second_hand: preOwned } = manifest;
  const preOwnedBrands = preOwned?.brands.join(", ");
  const priced = new Set(
    watches.filter((w) => readingsOf(w).length > 0).map((w) => w.brand),
  );
  const unpriced = brandsOf(watches).filter((brand) => !priced.has(brand));
  const { totals } = market.data;
  const { persistence } = pipeline.data;

  return (
    <div className="wrap page">
      <h1>Méthodologie et sources</h1>
      <p className="intro">
        D’où viennent les prix, comment ils sont contrôlés, ce que les chiffres
        veulent dire et ce qu’ils ne disent pas.
      </p>
      <nav className="contents" aria-label="Sommaire">
        <ol>
          {SECTIONS.map(([id, title]) => (
            <li key={id}>
              <a href={`#${id}`}>{title}</a>
            </li>
          ))}
        </ol>
      </nav>

      <Section id="demarche">
        <p>
          Le prix d’une montre dépend du vendeur, de l’état et de la devise. Le
          mot « prix » désigne aussi des choses différentes : un tarif
          conseillé, une offre de boutique, une enchère adjugée. Une médiane qui
          les mélange est fausse.
        </p>
        <p>
          CADRAN garde donc quatre informations avec chaque montant : la
          référence exacte, la nature du prix, sa date et sa source. Quand l’une
          manque, le prix n’entre pas dans les calculs.
        </p>
        <p>
          Le projet est indépendant. Il ne vend rien, ne touche aucune
          commission et n’a aucun lien avec les marques et les fournisseurs
          cités.
        </p>
      </Section>

      <Section id="sources">
        {manifest.sources.map((source) => {
          const covered = coverage.data.sources.find(
            (s) => s.source_id === source.source_id,
          );
          const fresh = freshness.data.find(
            (s) => s.source_id === source.source_id,
          );
          return (
            <article key={source.source_id}>
              <h3>{source.provider}</h3>
              <p>
                {available
                  .filter((s) => s.source_id === source.source_id)
                  .map(
                    (s) =>
                      `${priceType(s.price_type)} : ${plural(s.statistic.listings, "montre")}`,
                  )
                  .join(". ") ||
                  (source.source_id === preOwned?.source_id
                    ? `${priceType(SECOND_HAND)}, occasion : ${plural(preOwned.references, "référence")}`
                    : "Taux de change, pour convertir en euros les montants en devises")}
                . {typeset(source.coverage_limits)}
              </p>
              <dl className="facts">
                <div>
                  <dt>Licence</dt>
                  <dd>
                    <External href={source.terms_url}>
                      {source.license}
                    </External>
                  </dd>
                </div>
                <div>
                  <dt>Lecture</dt>
                  <dd>{frequency(source.refresh_interval_days)}</dd>
                </div>
                {fresh && (
                  <div>
                    <dt>Dernier relevé</dt>
                    <dd>{date(fresh.last_day)}</dd>
                  </div>
                )}
                {covered && (
                  <div>
                    <dt>Références reconnues</dt>
                    <dd>{number(covered.references)}</dd>
                  </div>
                )}
              </dl>
              <p className="note">{source.attribution}</p>
            </article>
          );
        })}
        <p>
          Les métadonnées de marques viennent aussi de Wikidata (CC0). Aucun
          site n’est aspiré. Une source n’est lue que si sa licence autorise la
          conservation, le calcul et la publication, avec une preuve datée.
        </p>
        {coverage.data.closed.length > 0 && (
          <p>
            Sources étudiées puis laissées de côté, faute d’autorisation :{" "}
            {coverage.data.closed.map((s) => s.provider).join(", ")}.
          </p>
        )}
      </Section>

      <Section id="prix">
        <p>
          Un prix observé est un montant lu dans une source à une date donnée.
          Il ne dit pas ce que vaut une montre. Sa nature indique ce qu’il
          décrit.
        </p>
        <Table
          caption="Natures de prix présentes dans le relevé"
          head={["Nature", "Ce qu’elle décrit", "Effectif"]}
        >
          {available.map((s) => (
            <tr key={s.id}>
              <th scope="row">
                {priceType(s.price_type)}
                <small>{provider(s.source_id)}</small>
              </th>
              <td className="prose">{DEFINITIONS[s.price_type]}</td>
              <td>{plural(s.statistic.listings, "montre")}</td>
            </tr>
          ))}
          {preOwned && (
            <tr>
              <th scope="row">
                {priceType(SECOND_HAND)}
                <small>{provider(preOwned.source_id)}</small>
              </th>
              <td className="prose">{DEFINITIONS[SECOND_HAND]}</td>
              <td>{plural(preOwned.references, "référence")}</td>
            </tr>
          )}
        </Table>
        {absent.length > 0 && (
          <>
            <p>Natures connues du moteur, sans source autorisée à ce jour :</p>
            <ul>
              {absent.map((type) => (
                <li key={type}>
                  <strong>{priceType(type)}.</strong> {DEFINITIONS[type]}
                </li>
              ))}
            </ul>
          </>
        )}
      </Section>

      <Section id="collecte">
        <h3>Collecte</h3>
        <p>
          Un programme Python lit les fichiers et les interfaces ouvertes, à
          raison d’une requête par seconde au plus vers une même source. Une
          source en panne n’empêche pas les autres et n’écrit rien.
        </p>
        <h3>Nettoyage</h3>
        <p>
          Les montants sont lus dans leur devise et convertis au taux de la
          Banque centrale européenne du jour. Les bracelets, coffrets et pièces
          détachées sont séparés des montres. Une montre vue trente jours de
          suite compte une fois.
        </p>
        <h3>Règles de qualité</h3>
        <ul>
          <li>
            Un montant nul, négatif, sans devise ou sans date de taux est écarté
            et compté.
          </li>
          <li>
            Si plus de 30 % des prix d’une source changent brutalement, le lot
            entier est refusé.
          </li>
          <li>Une collecte vide n’efface aucun prix déjà connu.</li>
          <li>
            Le contrat de la source est relu avant chaque publication : un droit
            retiré ferme la source.
          </li>
        </ul>
      </Section>

      <Section id="references">
        <p>
          Le catalogue vérifié contient {number(totals.catalog_references)}{" "}
          références, contrôlées une à une sur les pages des marques ou, pour
          les marques qui refusent les lectures automatiques, sur des extraits
          indexés. Chaque fiche dit laquelle des deux méthodes a servi.{" "}
          {plural(manifest.candidates, "autre référence", "autres références")},
          extraites de fichiers ouverts, attendent une vérification et
          n’apparaissent pas sur le site.
        </p>
        <p>
          Une montre est rattachée à une référence si la marque et la référence
          normalisée coïncident. Sur 911 titres jamais vus par le programme,
          l’évaluation de décembre 2026 n’a trouvé aucun faux rapprochement et
          99,1 % des références attendues. Il s’agissait de fiches produit : ce
          résultat ne vaut pas pour des annonces de particuliers.
        </p>
        <p>
          Deux prix d’une même référence ne sont comparés que si les
          codes-barres ne se contredisent pas et si les diamètres diffèrent d’un
          millimètre au plus.
        </p>
      </Section>

      <Section id="mesures">
        <dl className="definitions">
          <dt>Médiane</dt>
          <dd>La moitié des montres coûte moins, l’autre moitié coûte plus.</dd>
          <dt>Q1 et Q3</dt>
          <dd>
            Les quartiles. Un quart des prix est sous Q1, un quart au-dessus de
            Q3. Entre les deux se trouve la moitié centrale.
          </dd>
          <dt>Dispersion</dt>
          <dd>Écart entre Q3 et Q1, rapporté à la médiane.</dd>
          <dt>Effectif</dt>
          <dd>
            Nombre de montres du groupe. Sous cinq montres, aucune statistique
            n’est publiée.
          </dd>
        </dl>
        <p>
          Aucune moyenne n’est publiée : quelques montres très chères la
          déplaceraient. Les prix de plus de 45 jours sortent des calculs, un an
          pour une vente conclue. Deux sources ou deux natures de prix ne sont
          jamais réunies.
        </p>
        <h3>Évolution et indice</h3>
        <p>
          Le site trace une médiane à partir de {MIN_MEDIAN_DATES} dates
          réparties sur {MIN_HISTORY_DAYS} jours. Une médiane peut bouger parce
          que l’assortiment change. L’indice à composition constante corrige ce
          défaut en suivant les mêmes références. Le moteur ne le publie qu’avec
          cinq dates hebdomadaires, 90 jours d’historique et au moins 30
          références stables.
        </p>
        <p>
          <External
            href={`${REPOSITORY}/blob/main/docs/methodology/PRICE_STATISTICS.md`}
          >
            Formules et évaluation du rapprochement
          </External>
        </p>
      </Section>

      <Section id="limites">
        <Notice>
          <p>
            CADRAN ne lit aucune annonce d’occasion et ne peut pas produire une
            cote fiable.{" "}
            {preOwned
              ? `Il reprend les médianes déjà calculées par ${provider(preOwned.source_id)}, pour ${preOwnedBrands} seulement. `
              : "Aucune source ouverte n’autorise cet usage. "}
            Aucun accord n’a été signé avec un vendeur.
          </p>
        </Notice>
        <ul>
          <li>
            <strong>Les ventes d’occasion courantes.</strong> Les seules ventes
            relevées dépassent 250 000 dollars. Le bas et le milieu du marché en
            sont absents. Un prix demandé ne dit pas à combien la montre part.
          </li>
          <li>
            <strong>Le marché dans son ensemble.</strong> Chaque source est un
            catalogue choisi par son éditeur. Seules{" "}
            {number(totals.references_in_several_sources)} références figurent
            dans deux sources.
          </li>
          {unpriced.length > 0 && (
            <li>
              <strong>{LIST.format(unpriced)}.</strong> Aucune source ouverte ne
              donne de prix pour les références vérifiées de ces marques.
            </li>
          )}
          {preOwned && (
            <li>
              <strong>{preOwnedBrands} à l’état neuf.</strong> Seules des
              médianes d’occasion sont disponibles, une fois par mois.
            </li>
          )}
          <li>
            <strong>Les prix payés.</strong> Un tarif conseillé ou une offre de
            boutique ne prouve pas une vente.
          </li>
          <li>
            <strong>L’évolution des prix.</strong> L’historique a commencé en
            décembre 2026.
          </li>
          <li>
            <strong>L’état, la révision, la boîte et les papiers.</strong>{" "}
            Aucune source ne les décrit, et ils changent beaucoup le prix d’une
            montre d’occasion.
          </li>
        </ul>
        <p>
          Rien sur ce site n’est un conseil d’achat, de vente ou de placement.
        </p>
      </Section>

      <Section id="dates">
        <dl className="facts">
          <div>
            <dt>Relevé, jour de la dernière donnée</dt>
            <dd>{date(manifest.data_as_of)}</dd>
          </div>
          <div>
            <dt>Calcul des statistiques</dt>
            <dd>{dateTime(manifest.generated_at)}</dd>
          </div>
          <div>
            <dt>Publication du site</dt>
            <dd>{dateTime(manifest.published_at)}</dd>
          </div>
          <div>
            <dt>Origine du relevé</dt>
            <dd>
              {manifest.origin.run_id ? (
                <External
                  href={`${REPOSITORY}/actions/runs/${manifest.origin.run_id}`}
                >
                  {ORIGINS[manifest.origin.kind]}
                </External>
              ) : (
                ORIGINS[manifest.origin.kind]
              )}
            </dd>
          </div>
        </dl>
        <p>
          La collecte est prévue chaque jour à 6 h 15, heure de Paris. Si elle
          réussit, le site est reconstruit avec le nouveau relevé. Si elle
          échoue, le relevé précédent reste en ligne avec sa date, et un
          avertissement apparaît au-delà de {STALE_AFTER_DAYS} jours. Publier le
          site ne rajeunit pas les données.
        </p>
        <p>
          L’historique repose aujourd’hui sur {PERSISTENCE[persistence.kind]}.{" "}
          {!persistence.is_long_term &&
            "Sa conservation à long terme n’est pas garantie."}
        </p>
      </Section>

      <Section id="donnees">
        <p>
          Le site ne lit que ces fichiers, produits par le moteur et contrôlés
          avant chaque publication. Chacun porte sa source, sa licence, sa
          méthode et ses limites. Citez les sources d’origine si vous les
          réutilisez.
        </p>
        <Table
          caption="Fichiers du relevé en ligne"
          head={["Fichier", "Taille"]}
        >
          {Object.entries(manifest.files).map(([name, { bytes }]) => (
            <tr key={name}>
              <th scope="row">
                <a
                  href={`${import.meta.env.BASE_URL}data/exports/${name}`}
                  download
                >
                  {name}
                </a>
              </th>
              <td>{number(bytes / 1024, 0)} Ko</td>
            </tr>
          ))}
        </Table>
        <p>
          <External
            href={`${REPOSITORY}/tree/main/schemas/exports/${manifest.export_schema}`}
          >
            Schémas JSON, version {manifest.export_schema}
          </External>
        </p>
      </Section>

      <Section id="projet">
        <p>
          CADRAN est un projet personnel de Data Engineering et d’analyse du
          marché horloger, réalisé par Antonin CAVORY--DUPUIS. Le code est
          public, sous licence MIT.
        </p>
        <dl className="facts">
          <div>
            <dt>Collecte et calcul</dt>
            <dd>Python, Pydantic, SQLAlchemy, Alembic</dd>
          </div>
          <div>
            <dt>Stockage</dt>
            <dd>SQLite ou PostgreSQL</dd>
          </div>
          <div>
            <dt>Exécution</dt>
            <dd>GitHub Actions, GitHub Pages</dd>
          </div>
          <div>
            <dt>Site</dt>
            <dd>React, TypeScript, Vite</dd>
          </div>
        </dl>
        <p>
          <External href={REPOSITORY}>Dépôt GitHub</External>
        </p>
      </Section>
    </div>
  );
}
