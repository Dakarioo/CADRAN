import { ArrowRight, ArrowUpRight } from "lucide-react";
import { Actions, Plate, Stamp, WatchCard } from "./shared";
import {
  featured,
  brands,
  watches,
  priced,
  stats,
  euros,
  type Go,
} from "./model";
import { Intervals } from "./Analysis";

export function Home({
  d,
  go,
  filter,
}: {
  d: number;
  go: Go;
  filter: (brand: string) => void;
}) {
  const list = stats.find((r) => r.price_type === "retail_list")!;
  const intro = (
    <p className="lead">
      CADRAN distingue les prix conseillés du neuf, les prix affichés en
      boutique et les ventes d’exception.
    </p>
  );
  const counts = (
    <div className="counts">
      {[
        [watches.length, "Références vérifiées"],
        [brands.length, "Marques au catalogue"],
        [priced.length, "Références avec prix"],
      ].map(([n, label]) => (
        <div key={label}>
          <strong>{n}</strong> {label}
        </div>
      ))}
      <Stamp />
    </div>
  );
  return (
    <div className="wrap">
      {d === 0 ? (
        <>
          <section className="hero">
            <div className="copy">
              <div className="kicker ornament">Observatoire indépendant</div>
              <h1>
                Le marché horloger
                <br />
                <em>à la loupe.</em>
              </h1>
              {intro}
              <Actions go={go} />
            </div>
            <Plate d={d} />
          </section>
          <div className="ruler" />
          {counts}
        </>
      ) : d === 1 ? (
        <>
          <section className="journal">
            <div className="story">
              <div className="kicker">
                À la une &nbsp; / &nbsp; Prix du neuf
              </div>
              <h1>Que disent les prix conseillés des montres neuves&nbsp;?</h1>
              <p className="lead">
                Sur les {list.listings} montres relevées par MyWatchPrices, la
                moitié des tarifs se situe entre {euros(list.q1_eur)} et{" "}
                {euros(list.q3_eur)}. Les gammes varient fortement selon les
                marques.
              </p>
              <Actions go={go} />
            </div>
            <div className="exhibit">
              <div className="kicker">
                Fig. 01 &nbsp; / &nbsp; Distribution en euros
              </div>
              <h2>Les six marques les plus représentées</h2>
              <Intervals kind="retail_list" limit={6} />
              <p className="note">
                La bande couvre la moitié centrale des tarifs. Source ·
                MyWatchPrices, sélection de montres neuves abordables.
              </p>
            </div>
          </section>
          <div className="deck">
            <strong>Observatoire indépendant</strong>
            {intro}
          </div>
          {counts}
        </>
      ) : (
        <>
          <section className="industrial">
            <div className="copy">
              <div className="kicker">
                CADRAN &nbsp; / &nbsp; Observatoire indépendant
              </div>
              <h1>
                Le marché
                <br />
                horloger<span>.</span>
              </h1>
              {intro}
              <Actions go={go} />
            </div>
            <Plate d={d} />
          </section>
          {counts}
        </>
      )}
      <section className="selection">
        <div className="sectionTitle">
          <h2>Références à découvrir</h2>
          <button className="textlink" onClick={() => go(1)}>
            Tout explorer <ArrowRight size={17} />
          </button>
        </div>
        <div className="cards">
          {featured.map((w) => (
            <WatchCard key={w.watch_id} w={w} go={go} />
          ))}
        </div>
      </section>
      <section className="brandlist">
        <h2>Les marques</h2>
        <div>
          {brands.map((b) => (
            <button key={b} onClick={() => filter(b)}>
              {b} <ArrowUpRight size={16} />
            </button>
          ))}
        </div>
      </section>
    </div>
  );
}
