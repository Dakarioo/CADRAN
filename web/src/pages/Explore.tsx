import {
  ArrowLeft,
  ArrowRight,
  RotateCcw,
  Search,
  SlidersHorizontal,
} from "lucide-react";
import { useRef, useState } from "react";
import { useSearchParams } from "react-router";
import { Pending } from "../components/States";
import { WatchRow } from "../components/WatchRow";
import { Stamp } from "../components/Brand";
import { movement, priceType, SECOND_HAND } from "../data/labels";
import { useResources } from "../data/store";
import {
  brandsOf,
  DIAMETERS,
  filterWatches,
  NO_FILTER,
  PAGE_SIZE,
  PRICE_FILTERS,
  priceOf,
  readFilters,
  sortedPriceType,
  UNKNOWN,
  writeFilters,
  type Filters,
} from "../features/catalogue";
import { number, plural } from "../utils/format";

export default function Explore() {
  const resource = useResources(["manifest", "catalogue"]);
  const [params, setParams] = useSearchParams();
  const count = useRef<HTMLParagraphElement>(null);
  const [unfolded, setUnfolded] = useState(false);
  if (resource.state !== "ready") return <Pending resource={resource} />;
  const [manifest, { watches }] = resource.data;
  const filters = readFilters(params);
  const found = filterWatches(watches, filters);
  const pages = Math.max(1, Math.ceil(found.length / PAGE_SIZE));
  const page = Math.min(filters.page, pages);
  const shown = found.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE);
  // Any new filter starts again from the first page. The address is replaced: « back » leaves the catalogue.
  const change = (values: Partial<Filters>) =>
    setParams(writeFilters({ ...filters, page: 1, ...values }), {
      replace: true,
      preventScrollReset: true,
    });
  const turn = (to: number) => {
    setParams(writeFilters({ ...filters, page: to }));
    count.current?.focus();
    count.current?.scrollIntoView();
  };
  const movements = [
    ...new Set(watches.flatMap((w) => w.movement_type ?? [])),
  ].toSorted((a, b) => movement(a).localeCompare(movement(b)));
  const preOwned = watches.filter((w) => priceOf(w, SECOND_HAND)).length;
  const nature = sortedPriceType(filters);
  // Shown on the button that hides them on a narrow screen: a folded filter must not be forgotten.
  const active = writeFilters({ ...filters, q: "", page: 1 }).size;
  const natureLabel = priceType(nature).toLowerCase();
  const unranked =
    filters.sort.startsWith("prix") &&
    found.some((w) => !priceOf(w, nature)) &&
    found.some((w) => priceOf(w, nature));

  return (
    <section className="wrap page">
      <p className="mobileStamp">
        <Stamp day={manifest.data_as_of} />
      </p>
      <h1>Explorer les montres</h1>
      <p className="intro">
        {number(watches.length)} références, vérifiées une à une.{" "}
        {number(watches.filter((w) => w.prices.length).length)} ont un prix du
        neuf
        {preOwned > 0 &&
          `, ${number(preOwned)} une médiane de prix demandés d’occasion`}
        .
      </p>
      <form
        className="filters"
        role="search"
        aria-label="Catalogue"
        onSubmit={(e) => e.preventDefault()}
      >
        <label className="wide">
          Rechercher
          <span className="input">
            <Search size={18} aria-hidden="true" />
            <input
              id="query"
              type="search"
              value={filters.q}
              placeholder="Marque, modèle ou référence"
              onChange={(e) => change({ q: e.target.value })}
            />
          </span>
        </label>
        <button
          type="button"
          className="more"
          aria-expanded={unfolded}
          aria-controls="options"
          onClick={() => setUnfolded(!unfolded)}
        >
          <SlidersHorizontal size={18} aria-hidden="true" />
          Filtres et tri{active > 0 && ` (${active})`}
        </button>
        <div id="options" className={unfolded ? "open" : undefined}>
          <label>
            Marque
            <select
              value={filters.brand}
              onChange={(e) => change({ brand: e.target.value })}
            >
              <option value="">Toutes les marques</option>
              {brandsOf(watches).map((b) => (
                <option key={b}>{b}</option>
              ))}
            </select>
          </label>
          <label>
            Prix
            <select
              value={filters.price}
              onChange={(e) =>
                change({ price: e.target.value as Filters["price"] })
              }
            >
              <option value="">Avec ou sans prix</option>
              {Object.entries(PRICE_FILTERS)
                .filter(([value]) => value !== "occasion" || preOwned > 0)
                .map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
            </select>
          </label>
          <label>
            Mouvement
            <select
              value={filters.movement}
              onChange={(e) => change({ movement: e.target.value })}
            >
              <option value="">Tous les mouvements</option>
              {movements.map((m) => (
                <option key={m} value={m}>
                  {movement(m)}
                </option>
              ))}
              {watches.some((w) => !w.movement_type) && (
                <option value={UNKNOWN}>Non renseigné</option>
              )}
            </select>
          </label>
          <label>
            Diamètre
            <select
              value={filters.diameter}
              onChange={(e) =>
                change({ diameter: e.target.value as Filters["diameter"] })
              }
            >
              <option value="">Tous les diamètres</option>
              {Object.entries(DIAMETERS).map(([value, { label }]) => (
                <option key={value} value={value}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <label>
            Trier par
            <select
              value={filters.sort}
              onChange={(e) =>
                change({ sort: e.target.value as Filters["sort"] })
              }
            >
              <option value="marque">Marque</option>
              <option value="modele">Modèle</option>
              <option value="prix">{priceType(nature)}, croissant</option>
              <option value="prix-desc">
                {priceType(nature)}, décroissant
              </option>
            </select>
          </label>
          <button
            type="button"
            className="reset"
            disabled={!writeFilters(filters).size}
            onClick={() => {
              setParams({}, { replace: true });
              document.getElementById("query")?.focus();
            }}
          >
            <RotateCcw size={16} aria-hidden="true" />
            Réinitialiser
          </button>
        </div>
      </form>
      <p id="count" ref={count} className="kicker" tabIndex={-1} role="status">
        {plural(found.length, "référence")} sur {number(watches.length)}
      </p>
      {unranked && (
        <p className="note">
          Les montres sans {natureLabel} suivent, sans rang de prix.
        </p>
      )}
      {found.length ? (
        <>
          <h2 className="sr">Résultats</h2>
          <ul className="cards">
            {shown.map((w) => (
              <WatchRow
                key={w.watch_id}
                watch={w}
                sources={manifest.sources}
                query={filters.q}
                preferred={nature}
              />
            ))}
          </ul>
          {pages > 1 && (
            <nav className="pagination" aria-label="Pages du catalogue">
              <button
                type="button"
                className="square"
                disabled={page === 1}
                onClick={() => turn(page - 1)}
                aria-label="Page précédente"
              >
                <ArrowLeft aria-hidden="true" />
              </button>
              <span>
                Page {page} sur {pages}
              </span>
              <button
                type="button"
                className="square"
                disabled={page === pages}
                onClick={() => turn(page + 1)}
                aria-label="Page suivante"
              >
                <ArrowRight aria-hidden="true" />
              </button>
            </nav>
          )}
        </>
      ) : (
        <div className="empty">
          <h2>Aucune référence trouvée</h2>
          <p>Vérifiez la référence ou retirez un filtre.</p>
          <button
            type="button"
            className="primary"
            onClick={() =>
              setParams(writeFilters(NO_FILTER), { replace: true })
            }
          >
            Voir tout le catalogue
          </button>
        </div>
      )}
    </section>
  );
}
