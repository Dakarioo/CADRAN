import { createRoot, hydrateRoot } from "react-dom/client";
import { BrowserRouter } from "react-router";
import { App } from "./app/App";
import { matchPage, pageResources, preload } from "./app/pages";
import { statesOf } from "./data/store";
import "./styles/index.css";

const root = document.getElementById("root")!;
const base = import.meta.env.BASE_URL;
const pathname = location.pathname.slice(base.length - 1) || "/";
const application = (
  <BrowserRouter basename={base}>
    <App />
  </BrowserRouter>
);

async function start() {
  // A prerendered page is readable at once. It becomes interactive when its files have been read again and
  // checked. If one is missing, the page says so instead of leaving figures it could not verify.
  const isPrerendered = root.dataset.page === pathname && !location.search;
  await preload(pathname).catch(() => undefined);
  const ready = statesOf(pageResources(matchPage(pathname))).every(
    (state) => state === "ready",
  );
  if (isPrerendered && ready) hydrateRoot(root, application);
  else {
    root.replaceChildren();
    createRoot(root).render(application);
  }
}
void start();
