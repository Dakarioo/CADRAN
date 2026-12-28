import { createRoot } from "react-dom/client";
import { useLayoutEffect, useState } from "react";
import { Catalog, clean, Detail, Method } from "./Catalog";
import { Analysis } from "./Analysis";
import { Home } from "./Home";
import { Header, Footer } from "./shared";
import { LabBar, Compare, Kit } from "./Lab";
import {
  paths,
  pages,
  featured,
  watches,
  names,
  theme,
  types,
  type Go,
} from "./model";
import "./base.css";
import "./directions.css";
import "./lab.css";
import "./responsive.css";

const preview = new URLSearchParams(location.search).get("apercu");
function route() {
  const [dir, page, id] = location.hash.slice(1).split("/");
  return {
    d: ["0", "1", "2"].includes(dir) ? Number(dir) : 0,
    page: Math.max(0, paths.indexOf(page)),
    id:
      watches.find((w) => w.watch_id === id)?.watch_id ?? featured[0].watch_id,
  };
}
function App() {
  const [{ d, page, id }, setRoute] = useState(route);
  const [filters, update] = useState(() => {
    if (!preview || !(window.frameElement instanceof HTMLIFrameElement))
      return clean;
    // Same-origin, read-only catalogue preview. Filter values never enter the URL.
    const json = window.frameElement.getAttribute("data-filters");
    return json ? { ...clean, ...JSON.parse(json) } : clean;
  });
  const [kind, setKind] = useState(
    preview && [...Object.keys(types), "pairs"].includes(preview)
      ? preview
      : "retail_list",
  );
  const [previous, setPrevious] = useState(0);
  const [example, setExample] = useState(0);
  const w = watches.find((w) => w.watch_id === id)!;
  function navigate(dir: number, p: number, watch = id) {
    if (page !== 6) setPrevious(page);
    const hash = "#" + dir + "/" + paths[p] + "/" + watch;
    if (hash !== location.hash) {
      history.pushState(null, "", hash);
      setRoute(route());
    }
    if (p !== page || p === 6) {
      window.scrollTo(0, 0);
      requestAnimationFrame(() =>
        document.querySelector("main")?.focus({ preventScroll: true }),
      );
    }
  }
  const go: Go = (p, i) => navigate(d, p, i);
  function search() {
    go(1);
    requestAnimationFrame(() => document.getElementById("query")?.focus());
  }
  useLayoutEffect(() => {
    const back = () => setRoute(route());
    const key = (e: KeyboardEvent) => {
      if (
        e.key === "/" &&
        !e.ctrlKey &&
        !e.metaKey &&
        !e.altKey &&
        !document.querySelector("dialog[open]") &&
        !(e.target instanceof HTMLInputElement)
      ) {
        e.preventDefault();
        search();
      }
    };
    window.addEventListener("popstate", back);
    window.addEventListener("keydown", key);
    document.title =
      "CADRAN · " + pages[page] + (page === 6 ? "" : " · " + names[d]);
    return () => {
      window.removeEventListener("popstate", back);
      window.removeEventListener("keydown", key);
    };
  });
  const compare = page === 6 && !preview;
  return (
    <>
      <a
        className="skip"
        href="#main"
        onClick={(e) => {
          e.preventDefault();
          document.querySelector("main")?.focus();
        }}
      >
        Aller au contenu
      </a>
      {!preview && (
        <LabBar
          d={d}
          page={page}
          go={go}
          choose={(i) => navigate(i, compare ? previous : page)}
        />
      )}
      {compare ? (
        <main id="main" tabIndex={-1}>
          <Compare
            filters={JSON.stringify(filters)}
            open={navigate}
            id={id}
            kind={kind}
            initial={previous}
          />
        </main>
      ) : (
        <div key={d} className={"skin d" + d} style={theme(d)}>
          <Header d={d} page={page} go={go} search={search} />
          <main id="main" tabIndex={-1}>
            {page === 0 && (
              <Home
                d={d}
                go={go}
                filter={(brand) => {
                  update({ ...clean, brand });
                  go(1);
                }}
              />
            )}
            {page === 1 && (
              <Catalog filters={filters} update={update} go={go} />
            )}
            {page === 2 && <Analysis kind={kind} setKind={setKind} go={go} />}
            {page === 3 && <Method />}
            {page === 4 && <Detail w={w} go={go} />}
            {page === 5 && (
              <Kit d={d} go={go} state={example} setState={setExample} />
            )}
          </main>
          <Footer go={go} />
        </div>
      )}
    </>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
