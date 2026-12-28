import { useState, useRef, useEffect } from "react";
import {
  ArrowRight,
  Columns3,
  Palette,
  Layers,
  TriangleAlert,
  CheckCircle,
  Clock3,
} from "lucide-react";
import {
  colors,
  featured,
  fontNames,
  metrics,
  names,
  pages,
  paths,
  theme,
  titles,
  tokens,
  type Go,
} from "./model";
import { Logo, Mark, WatchCard } from "./shared";
import { Intervals } from "./Analysis";

export function LabBar({
  d,
  page,
  choose,
  go,
}: {
  d: number;
  page: number;
  choose: (i: number) => void;
  go: Go;
}) {
  return (
    <nav className="lab" aria-label="Laboratoire de design">
      <div className="labTitle">
        <Layers size={17} /> Laboratoire <span>04A</span>
      </div>
      <div className="switch">
        {names.map((n, i) => (
          <button
            key={i}
            onClick={() => choose(i)}
            aria-pressed={i === d && page !== 6}
          >
            <small>0{i + 1}</small>
            {n}
          </button>
        ))}
      </div>
      <div className="tools">
        {[Palette, Columns3].map((Icon, i) => (
          <button
            key={i}
            aria-label={pages[i + 5]}
            onClick={() => go(5 + i)}
            aria-pressed={page === 5 + i}
          >
            <Icon size={16} />
            <span>{pages[i + 5]}</span>
          </button>
        ))}
      </div>
    </nav>
  );
}
function Swatches({ d, all = false }: { d: number; all?: boolean }) {
  return (
    <div className={all ? "swatches full" : "swatches"}>
      {colors[d].map((c, i) => (
        <div key={i} title={tokens[i] + " " + c}>
          <i style={{ backgroundColor: c }} />
          {all && (
            <span>
              {tokens[i]}
              <br />
              <strong>{c}</strong>
            </span>
          )}
        </div>
      ))}
    </div>
  );
}
export function Kit({
  d,
  go,
  state,
  setState,
}: {
  d: number;
  go: Go;
  state: number;
  setState: (i: number) => void;
}) {
  return (
    <section className="wrap page kit">
      <div className="kicker">Composants · Direction 0{d + 1}</div>
      <h1>{titles[d]}</h1>
      <div className="specimens">
        <Logo d={d} />
        <Mark d={d} />
        <div className="reverse">
          <Logo d={d} />
        </div>
      </div>
      <h2>Palette</h2>
      <Swatches d={d} all />
      <h2>Typographies</h2>
      <div className="samples">
        <div>
          <h3>Le temps et la mesure</h3>
          {fontNames[d]} · Titres
        </div>
        <div>
          <p>Une référence, deux prix du neuf.</p>
          {d === 2 ? "Manrope" : "IBM Plex Sans"} · Corps
        </div>
        <div>
          <p className="mono">0123456789 · Q1 / Q3</p>IBM Plex Mono · Repères
        </div>
      </div>
      <h2>États de lecture</h2>
      <div className="tabs">
        {[
          "Disponible",
          "Partiel",
          "Insuffisant",
          "Ancien",
          "Non autorisé",
          "Erreur",
        ].map((n, i) => (
          <button
            key={n}
            onClick={() => setState(i)}
            aria-pressed={state === i}
          >
            {n}
          </button>
        ))}
      </div>
      <div
        className={
          "notice example " + (state === 0 ? "ok" : state >= 4 ? "bad" : "")
        }
      >
        {state === 0 ? (
          <CheckCircle />
        ) : state >= 4 ? (
          <TriangleAlert />
        ) : (
          <Clock3 />
        )}
        Exemple d’interface ·{" "}
        {
          [
            "Prix relevé et daté",
            "Couverture limitée à un commerçant",
            "Donnée indisponible",
            "Relevé ancien, vérifier la date",
            "Publication interdite par la source",
            "Impossible de lire le relevé",
          ][state]
        }
      </div>
      <h2>Fiche et distribution</h2>
      <div className="kitGrid">
        <div>
          <WatchCard go={go} w={featured[0]} />
          <button className="primary" onClick={() => go(1)}>
            Tester les filtres <ArrowRight size={18} />
          </button>
        </div>
        <div>
          <Intervals kind="retail_list" limit={4} />
          <p className="note">
            MyWatchPrices · Tarifs conseillés du neuf en euros · Quatre marques
            les plus représentées
          </p>
        </div>
      </div>
    </section>
  );
}
function Preview({
  d,
  view,
  id,
  kind,
  filters,
}: {
  filters: string;
  d: number;
  view: number;
  id: string;
  kind: string;
}) {
  const el = useRef<HTMLDivElement>(null);
  useEffect(() => {
    const box = el.current!;
    const resize = new ResizeObserver(() =>
      box.style.setProperty("--scale", String(box.clientWidth / 1200)),
    );
    resize.observe(box);
    return () => resize.disconnect();
  }, []);
  return (
    <div className="preview" ref={el} inert>
      <iframe
        data-filters={filters}
        tabIndex={-1}
        title={"Aperçu " + names[d]}
        src={
          "/?apercu=" +
          encodeURIComponent(kind) +
          "#" +
          d +
          "/" +
          paths[view] +
          "/" +
          id
        }
      />
    </div>
  );
}
export function Compare({
  open,
  id,
  kind,
  initial,
  filters,
}: {
  filters: string;
  open: (i: number, v: number) => void;
  id: string;
  kind: string;
  initial: number;
}) {
  const [view, setView] = useState(initial);
  return (
    <section className="comparison">
      <div className="kicker">Laboratoire CADRAN · 04A</div>
      <h1>Comparer les directions</h1>
      <div className="tabs">
        {[0, 1, 4, 2, 3, 5].map((i) => (
          <button key={i} aria-pressed={view === i} onClick={() => setView(i)}>
            {pages[i]}
          </button>
        ))}
      </div>
      <div className="columns">
        {names.map((n, i) => (
          <article key={i} className={"skin d" + i} style={theme(i)}>
            <button className="open" onClick={() => open(i, view)}>
              <Preview
                filters={filters}
                d={i}
                view={view}
                id={id}
                kind={kind}
              />
              <span>
                Ouvrir · {n} <ArrowRight size={18} />
              </span>
            </button>
            <div className="compareBody">
              <Logo d={i} />
              <h2>{titles[i]}</h2>
              <p>
                {fontNames[i]}
                {i === 2 ? "" : " · IBM Plex Sans"}
              </p>
              <Swatches d={i} />
              <dl>
                {Object.entries(metrics).map(([m, v]) => (
                  <div key={m}>
                    <dt>{m}</dt>
                    <dd>{v[i]}</dd>
                  </div>
                ))}
              </dl>
            </div>
          </article>
        ))}
      </div>
    </section>
  );
}
