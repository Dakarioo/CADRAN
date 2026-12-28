// Entry of the prerendering: the same application, rendered to text with files read from the disk.
import { renderToString } from "react-dom/server";
import { StaticRouter } from "react-router";
import { App } from "./app/App";
import { metaOf } from "./app/meta";
import { loadPage, matchPage, PATHS } from "./app/pages";
import { seed } from "./data/store";

export { metaOf, matchPage, PATHS, seed };

export async function render(pathname: string): Promise<string> {
  await loadPage(matchPage(pathname).name);
  const base = import.meta.env.BASE_URL;
  return renderToString(
    <StaticRouter basename={base} location={base.replace(/\/$/, "") + pathname}>
      <App />
    </StaticRouter>,
  );
}
