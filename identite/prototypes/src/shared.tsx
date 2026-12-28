import {
  ArrowRight,
  ArrowUpRight,
  Search,
  X,
  CalendarDays,
} from "lucide-react";
import { useRef } from "react";
import {
  day,
  date,
  euros,
  types,
  src,
  warnings,
  type Go,
  type Watch,
} from "./model";
import atelier from "../../assets/atelier.webp";
import manufacture from "../../assets/manufacture.webp";

export function Mark({ d }: { d: number }) {
  return (
    <svg
      className="mark"
      viewBox="0 0 48 48"
      fill="none"
      stroke="currentColor"
      aria-hidden="true"
    >
      {d === 0 ? (
        <>
          <path
            d="M41 12a21 21 0 1 0 0 24M35 16a14 14 0 1 0 0 16"
            strokeWidth="2.1"
          />
          {Array.from({ length: 31 }, (_, i) => (
            <path
              key={i}
              d={i % 5 ? "M24 5v2" : "M24 3v6"}
              transform={"rotate(" + (i * 10 - 240) + " 24 24)"}
            />
          ))}
          <path d="M21 24h26M24 21v6" strokeWidth="1.7" />
        </>
      ) : d === 1 ? (
        <g strokeWidth="2">
          <path strokeWidth="3" d="M42 13a21 21 0 1 0 0 22" />
          <path d="M4 17h34M4 31h34M3 24h43M24 3v42M24 3c-15 7-15 35 0 42M24 3c15 7 15 35 0 42" />
        </g>
      ) : (
        <path
          strokeWidth="5"
          d="M45 5H20L5 20v23h24l14-14M43 17H24l-7 7v7h16"
        />
      )}
    </svg>
  );
}
export function Logo({ d }: { d: number }) {
  return (
    <span className="logo">
      <Mark d={d} />
      CADRAN
    </span>
  );
}
export function Stamp() {
  return (
    <span className="stamp">
      <CalendarDays size={15} />
      Relevé du {date(day)}
    </span>
  );
}
export function Header({
  d,
  go,
  page,
  search,
}: {
  d: number;
  go: Go;
  page: number;
  search: () => void;
}) {
  return (
    <header className="mast wrap">
      <a
        href={"#" + d + "/accueil"}
        onClick={(e) => {
          e.preventDefault();
          go(0);
        }}
      >
        <Logo d={d} />
      </a>
      {d === 1 && (
        <div className="edition">
          <strong>Bulletin de l’horlogerie</strong>
          <Stamp />
        </div>
      )}
      <nav aria-label="Prototype">
        {["Accueil", "Explorer", "Analyse", "Méthodologie"].map((p, i) => (
          <button
            key={i}
            aria-current={(page === 4 ? 1 : page) === i ? "page" : undefined}
            onClick={() => go(i)}
          >
            {p}
          </button>
        ))}
      </nav>
      <button
        className="find"
        onClick={search}
        aria-label="Rechercher une montre"
      >
        <Search size={18} />
        <span>Rechercher</span>
        <kbd>/</kbd>
      </button>
    </header>
  );
}
export function Plate({ d }: { d: number }) {
  const ref = useRef<HTMLDialogElement>(null);
  const url = d === 0 ? atelier : manufacture;
  const label = d === 0 ? "Mouvement mécanique" : "Détail de cadran";
  return (
    <figure className="plate">
      <img
        src={url}
        alt={
          d === 0
            ? "Gravure d’un mouvement aux ponts ornés et roues en laiton"
            : "Détail de cadran vert guilloché aux index facettés"
        }
      />
      <figcaption>
        <span>Fig. 0{d === 0 ? 1 : 2}</span> {label}
      </figcaption>
      <button
        className="zoom"
        aria-label="Agrandir l’illustration"
        onClick={() => ref.current?.showModal()}
      >
        <Search size={18} />
      </button>
      <dialog ref={ref} aria-label={label}>
        <button aria-label="Fermer" onClick={() => ref.current?.close()}>
          <X />
        </button>
        <img src={url} alt={label} />
        <p>
          Étude visuelle originale · Illustration sans référence commerciale
        </p>
      </dialog>
    </figure>
  );
}
export function WatchCard({ w, go }: { w: Watch; go: Go }) {
  const p = w.prices[0];
  return (
    <button className="card" onClick={() => go(4, w.watch_id)}>
      <span className="identity">
        <span className="kicker">{w.brand}</span>
        <strong>{w.model}</strong>
        <span className="mono">{w.reference}</span>
      </span>
      <span className="reading">
        {p ? (
          <>
            <span>{types[p.price_type]} · neuf</span>
            <b>{euros(p.price_eur)}</b>
            <small>
              {src(p.source_id).provider}
              {w.prices.length > 1 ? " · + 1 prix" : ""}
            </small>
          </>
        ) : (
          <span>Prix indisponible</span>
        )}
      </span>
      <ArrowUpRight size={19} />
    </button>
  );
}
export function Actions({ go }: { go: Go }) {
  return (
    <div className="actions">
      <button className="primary" onClick={() => go(1)}>
        Explorer les montres <ArrowRight size={18} />
      </button>
      <button className="textlink" onClick={() => go(2)}>
        Voir l’analyse <ArrowUpRight size={16} />
      </button>
    </div>
  );
}
export function Footer({ go }: { go: Go }) {
  return (
    <footer className="wrap">
      <p>{warnings[0]}</p>
      <button className="textlink" onClick={() => go(3)}>
        Sources et licences <ArrowUpRight size={15} />
      </button>
      <div>
        CADRAN · Laboratoire d’identité 04A · Instantané du {date(day)}
        <br />
        Données adaptées par CADRAN ·{" "}
        <a href="https://mywatchprices.com/presse/">MyWatchPrices</a> (CC BY
        4.0) ·{" "}
        <a href="https://galerie-des-montres.fr/observatoire-montres">
          Galerie des Montres
        </a>{" "}
        (Licence Ouverte 2.0) ·{" "}
        <a href="https://mostexpensivewatches.net/terms">
          MostExpensiveWatches.net, Watch auction results 2026
        </a>{" "}
        (CC BY 4.0) · Banque centrale européenne
      </div>
    </footer>
  );
}
