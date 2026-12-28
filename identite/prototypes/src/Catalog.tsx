import {
  ArrowLeft,
  ArrowRight,
  ArrowUpRight,
  Search,
  RotateCcw,
} from "lucide-react";
import {
  brands,
  date,
  day,
  euros,
  featured,
  materials,
  movements,
  normalize,
  pairs,
  sources,
  src,
  types,
  watches,
  type Go,
  type Watch,
} from "./model";
import { WatchCard, Stamp } from "./shared";
export const clean = { q: "", brand: "", kind: "", page: 0 };
export function Catalog({
  filters,
  update,
  go,
}: {
  filters: typeof clean;
  update: (value: typeof clean) => void;
  go: Go;
}) {
  const { q, brand, kind, page } = filters;
  const list = [
    ...featured,
    ...watches.filter((w) => !featured.includes(w)),
  ].filter(
    (w) =>
      (!brand || w.brand === brand) &&
      q
        .trim()
        .split(/\s+/)
        .every((part) =>
          normalize(
            [w.brand, w.model, w.collection, w.reference].join(" "),
          ).includes(normalize(part)),
        ) &&
      (!kind ||
        (kind === "empty"
          ? !w.prices.length
          : kind === "both"
            ? w.prices.length === 2
            : w.prices.some((p) => p.price_type === kind))),
  );
  const change = (page: number) => {
    update({ ...filters, page });
    document.querySelector<HTMLElement>("#count")?.focus();
  };
  return (
    <section className="wrap page">
      <Stamp />
      <h1>Explorer les montres</h1>
      <div className="filters">
        <label>
          Rechercher
          <span className="input">
            <Search size={18} />
            <input
              id="query"
              type="search"
              value={q}
              placeholder="Marque, modèle ou référence"
              onChange={(e) =>
                update({ ...filters, q: e.target.value, page: 0 })
              }
            />
          </span>
        </label>
        <label>
          Marque
          <select
            value={brand}
            onChange={(e) =>
              update({ ...filters, brand: e.target.value, page: 0 })
            }
          >
            <option value="">Toutes les marques</option>
            {brands.map((b) => (
              <option key={b}>{b}</option>
            ))}
          </select>
        </label>
        <label>
          Prix du neuf
          <select
            value={kind}
            onChange={(e) =>
              update({ ...filters, kind: e.target.value, page: 0 })
            }
          >
            <option value="">Tous les relevés</option>
            <option value="retail_list">Prix conseillé</option>
            <option value="retail_offer">Prix affiché</option>
            <option value="both">Deux prix</option>
            <option value="empty">Sans prix</option>
          </select>
        </label>
        <button
          className="reset"
          disabled={!q && !brand && !kind && !page}
          onClick={() => update(clean)}
        >
          <RotateCcw size={16} />
          Réinitialiser
        </button>
      </div>
      <p id="count" className="kicker" tabIndex={-1} aria-live="polite">
        {list.length} référence{list.length !== 1 ? "s" : ""} sur{" "}
        {watches.length}
      </p>
      {list.length ? (
        <>
          <div className="cards">
            {list.slice(page * 12, page * 12 + 12).map((w) => (
              <WatchCard key={w.watch_id} w={w} go={go} />
            ))}
          </div>
          {list.length > 12 && (
            <div className="pagination">
              <button
                disabled={page === 0}
                onClick={() => change(page - 1)}
                aria-label="Page précédente"
              >
                <ArrowLeft />
              </button>
              Page {page + 1} sur {Math.ceil(list.length / 12)}
              <button
                aria-label="Page suivante"
                disabled={(page + 1) * 12 >= list.length}
                onClick={() => change(page + 1)}
              >
                <ArrowRight />
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="empty">
          <h2>Aucune référence trouvée</h2>
          <p>Vérifiez la référence ou retirez un filtre.</p>
          <button className="primary" onClick={() => update(clean)}>
            Voir tout le catalogue
          </button>
        </div>
      )}
    </section>
  );
}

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
            key={i}
            d={
              i % 10 === 0
                ? "M150 19v13"
                : i % 2 === 0
                  ? "M150 19v8"
                  : "M150 19v4"
            }
            strokeWidth={i % 10 === 0 ? 2 : 0.6}
            transform={"rotate(" + i * 3 + " 150 112)"}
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
      <figcaption>Ø {numberLabel(value)} mm</figcaption>
      <small>Schéma de diamètre · hors échelle</small>
    </figure>
  );
}
function numberLabel(value: number) {
  return value.toLocaleString("fr-FR");
}
export function Detail({ w, go }: { w: Watch; go: Go }) {
  const pair = pairs.find(
    (r) => r.brand === w.brand && r.reference === w.reference,
  );
  const facts = [
    ["Collection", w.collection],
    ["Diamètre", w.case_diameter_mm && numberLabel(w.case_diameter_mm) + " mm"],
    ["Mouvement", w.movement_type && movements[w.movement_type]],
    ["Boîtier", w.case_material && materials[w.case_material]],
    [
      "Étanchéité",
      w.water_resistance_m !== null ? w.water_resistance_m + " m" : null,
    ],
    ["Lancement", w.release_year],
  ];
  return (
    <section className="wrap page">
      <button className="textlink back" onClick={() => go(1)}>
        <ArrowLeft size={17} /> Catalogue
      </button>
      <div className="detail">
        <div>
          <div className="kicker">
            {w.brand} · Réf. {w.reference}
          </div>
          <h1>{w.model}</h1>
          <dl>
            {facts.map(([k, v]) => (
              <div key={k}>
                <dt>{k}</dt>
                <dd>{v ?? "Donnée indisponible"}</dd>
              </div>
            ))}
          </dl>
          <p className="note">
            <a href={w.source_url}>Fiche du fabricant ↗</a> ·{" "}
            {w.verification_method === "search_index"
              ? "Vérification par extrait indexé"
              : "Page officielle consultée"}{" "}
            le {date(w.source_verified_at)}
          </p>
        </div>
        {w.case_diameter_mm && <Calibre value={w.case_diameter_mm} />}
      </div>
      <div className="sectionTitle">
        <h2>Prix du neuf</h2>
        <Stamp />
      </div>
      <div className="prices">
        {["retail_list", "retail_offer"].map((kind) => {
          const price = w.prices.find((p) => p.price_type === kind);
          return (
            <article key={kind}>
              <div className="kicker">{types[kind]}</div>
              {price ? (
                <>
                  <h3>{euros(price.price_eur)}</h3>
                  <a href={price.url}>
                    {src(price.source_id).provider} <ArrowUpRight size={16} />
                  </a>
                  <p className="note">
                    Relevé le {date(price.observed_on)} ·{" "}
                    {price.price_dated_on
                      ? "Prix daté du " + date(price.price_dated_on)
                      : "Date du prix inconnue"}
                  </p>
                </>
              ) : (
                <p>Donnée indisponible</p>
              )}
            </article>
          );
        })}
      </div>
      {w.prices.length === 2 && (
        <p className="notice">
          {pair
            ? "Le commerçant affiche un écart de " +
              numberLabel(Number((pair.gap_ratio * 100).toFixed(2))) +
              " % par rapport au tarif conseillé. Il s’agit de deux prix du neuf."
            : "Comparaison écartée. Les identifiants GTIN divergent entre les sources."}
        </p>
      )}
      <p>
        Historique insuffisant pour tracer une évolution. Aucun résultat de
        vente documenté pour cette référence.
      </p>
      <button className="textlink" onClick={() => go(3)}>
        Lire la méthodologie <ArrowRight size={16} />
      </button>
    </section>
  );
}

export function Method() {
  return (
    <section className="wrap page">
      <Stamp />
      <h1>Méthodologie</h1>
      <p className="intro">
        CADRAN est un observatoire indépendant. Les données de cette édition
        sont figées au {date(day)}. Elles ne permettent aucune estimation de
        l’occasion courante.
      </p>
      <div className="method">
        <h2>01 &nbsp; Les sources</h2>
        <div>
          {sources.map((s) => (
            <article key={s.source_id}>
              <h3>
                <a href={s.terms_url}>
                  {s.provider} <ArrowUpRight size={17} />
                </a>
              </h3>
              <p>
                {s.source_id === "mywatchprices"
                  ? "Tarif conseillé par la marque. "
                  : s.source_id === "galerie_des_montres"
                    ? "Prix proposé à la vente, sans preuve de transaction. "
                    : "Adjudications avec frais compris ou non précisés, et ventes confirmées séparées. "}
                {s.coverage_limits}
              </p>
              <small>
                {s.attribution} · Dernier relevé le {date(s.last_day)}
              </small>
            </article>
          ))}
          <p>
            CADRAN sélectionne les fiches et calcule les statistiques, avec les
            taux de la Banque centrale européenne pour les conversions. Les
            marques citées ne parrainent pas le projet.
          </p>
          <p>
            <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>{" "}
            ·{" "}
            <a href="https://www.etalab.gouv.fr/licence-ouverte-open-licence/">
              Licence Ouverte 2.0
            </a>
          </p>
        </div>
      </div>
      <div className="method">
        <h2>02 &nbsp; Le catalogue</h2>
        <div>
          <p>
            Le catalogue vérifié contient 219 références, dont 161 avec prix.
            Les caractéristiques proviennent de pages de marques ou d’extraits
            indexés. Les champs inconnus restent vides. Les 627 références
            candidates sont exclues.
          </p>
          <p>
            La comparaison du neuf exige une marque et une référence normalisée
            identiques, des codes GTIN sans contradiction et au plus un
            millimètre d’écart entre diamètres connus. Un prix affiché inférieur
            au tarif conseillé ne mesure aucune décote d’occasion.
          </p>
        </div>
      </div>
      <div className="method">
        <h2>03 &nbsp; Les mesures</h2>
        <div>
          <p>
            Une montre compte une fois dans son groupe. La médiane partage les
            prix en deux. Q1 et Q3 encadrent la moitié centrale. Le moteur
            sépare les sources et les natures de prix. Il exige cinq montres
            pour publier les quantiles.
          </p>
          <p>
            Un prix individuel peut être disponible même si la distribution est
            partielle. Un effectif insuffisant ou une publication interdite ne
            produit aucune estimation. Un relevé ancien doit conserver sa date.
          </p>
          <p>
            Pour un indice, il faudrait notamment cinq dates hebdomadaires, 90
            jours et au moins 30 références stables. Le recul manque. Une
            variation d’assortiment peut déplacer une médiane sans changement de
            tarif.
          </p>
          <a href="https://github.com/Dakarioo/CADRAN/blob/main/docs/analytics/ANALYTICS_V2.md">
            Méthode statistique complète ↗
          </a>
        </div>
      </div>
    </section>
  );
}
