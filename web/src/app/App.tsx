import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigationType } from "react-router";
import { Notice } from "../components/States";
import { useResources } from "../data/store";
import type { WatchFile } from "../types/site";
import { Layout } from "./Layout";
import { metaOf } from "./meta";
import {
  loadPage,
  matchPage,
  pageComponent,
  pageResources,
  type PageName,
} from "./pages";

/** A link to a section waits for the page to be there. On « back », the browser restores the position itself. */
function Arrival() {
  const { hash } = useLocation();
  const navigation = useNavigationType();
  useEffect(() => {
    if (!hash || navigation === "POP") return;
    const section = document.getElementById(hash.slice(1));
    if (!section) return;
    section.tabIndex = -1;
    section.focus({ preventScroll: true });
    section.scrollIntoView();
  }, [hash, navigation]);
  return null;
}

/** The code of a page arrives on demand. After a new publication the old file is gone: reloading fixes it. */
function LazyPage({
  name,
  id = "",
  ready,
}: {
  name: PageName;
  id?: string;
  ready: boolean;
}) {
  const [outcome, setOutcome] = useState<{ name: PageName; failed: boolean }>();
  const Page = pageComponent(name);
  const { key } = useLocation();
  // What this render showed, not what is loaded now: the code may arrive between the render and the effect.
  const shown = Page !== undefined;
  useEffect(() => {
    if (shown) return;
    let current = true;
    loadPage(name).then(
      () => current && setOutcome({ name, failed: false }),
      () => current && setOutcome({ name, failed: true }),
    );
    return () => {
      current = false;
    };
  }, [name, shown]);
  if (Page)
    return (
      <>
        {/* Read from a registry filled once per page: the component keeps its identity between renders. */}
        {/* oxlint-disable-next-line react/static-components */}
        <Page id={id} />
        {ready && <Arrival key={key} />}
      </>
    );
  if (outcome?.name === name && outcome.failed)
    return (
      <div className="wrap page" role="alert">
        <Notice kind="warning">
          Cette page n’a pas pu être chargée. Une nouvelle version du site vient
          peut-être d’être publiée.{" "}
          <button
            type="button"
            className="inline"
            onClick={() => location.reload()}
          >
            Recharger
          </button>
        </Notice>
      </div>
    );
  return (
    <div
      className="wrap page pending"
      role="status"
      aria-label="Chargement de la page"
    />
  );
}

function setMeta(name: string, content: string) {
  document
    .querySelector(`meta[name="${name}"], meta[property="${name}"]`)
    ?.setAttribute("content", content);
}

export function App() {
  const { pathname, hash } = useLocation();
  const navigation = useNavigationType();
  const page = matchPage(pathname);
  const resource = useResources(pageResources(page));
  const file =
    page.name === "watch" && resource.state === "ready"
      ? (resource.data[1] as WatchFile)
      : undefined;
  const { title, description } = metaOf(page.name, file?.watch);

  useEffect(() => {
    document.title = title;
    setMeta("description", description);
    setMeta("og:title", title);
    setMeta("og:description", description);
    const canonical = document.querySelector<HTMLLinkElement>(
      'link[rel="canonical"]',
    );
    if (canonical) canonical.href = location.origin + location.pathname;
  }, [title, description]);

  // From now on the buttons answer. Read by the browser tests.
  useEffect(() => {
    document.documentElement.dataset.ready = "";
  }, []);

  // After a change of page: back to the top, and the keyboard restarts at the content.
  const previous = useRef(pathname);
  useEffect(() => {
    if (previous.current === pathname) return;
    previous.current = pathname;
    if (hash) return;
    if (navigation !== "POP") window.scrollTo(0, 0);
    document.getElementById("contenu")?.focus({ preventScroll: true });
  }, [pathname, hash, navigation]);

  return (
    <Layout>
      <div
        key={pathname}
        className={navigation === "POP" ? undefined : "enter"}
      >
        <LazyPage
          name={page.name}
          id={page.id}
          ready={resource.state === "ready"}
        />
      </div>
    </Layout>
  );
}
