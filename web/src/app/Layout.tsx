import { Menu, Search, X } from "lucide-react";
import {
  useCallback,
  useEffect,
  useState,
  useSyncExternalStore,
  type ReactNode,
} from "react";
import { Link, useLocation } from "react-router";
import { Logo, Stamp } from "../components/Brand";
import { CompareTray } from "../components/CompareTray";
import { External } from "../components/Links";
import { SearchDialog, useSearchShortcut } from "../components/SearchDialog";
import { Notice } from "../components/States";
import { useResources } from "../data/store";
import { comparisonPath, useSelection } from "../features/comparison";
import { ageInDays, isStale } from "../features/freshness";
import type { Manifest } from "../types/site";
import { date, dateTime, plural } from "../utils/format";
import { matchPage, preload, type PageName } from "./pages";

export const REPOSITORY = "https://github.com/Dakarioo/CADRAN";

const NAVIGATION: [PageName, string, string][] = [
  ["home", "/", "Accueil"],
  ["explore", "/explorer", "Explorer"],
  ["market", "/marche", "Marché"],
  ["compare", "/comparer", "Comparer"],
  ["method", "/methodologie", "Méthodologie"],
];

function Header({
  page,
  day,
  search,
}: {
  page: PageName;
  day?: string;
  search: () => void;
}) {
  const { pathname } = useLocation();
  const selection = useSelection();
  // The menu belongs to the page where it was opened: going elsewhere closes it.
  const [openOn, setOpenOn] = useState<string>();
  const open = openOn === pathname;
  // Listened to on the window: Safari does not give the focus to a button that is clicked or touched.
  useEffect(() => {
    if (!open) return;
    function onKeyDown(event: KeyboardEvent) {
      if (event.key !== "Escape") return;
      setOpenOn(undefined);
      document.getElementById("menu-button")?.focus();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
  return (
    <header className="mast wrap">
      <Link to="/" className="home" aria-label="CADRAN, accueil">
        <Logo />
      </Link>
      <div className="edition">
        <strong>Bulletin de l’horlogerie</strong>
        {day && <Stamp day={day} />}
      </div>
      <button
        type="button"
        className="find"
        onClick={search}
        aria-label="Rechercher une montre"
      >
        <Search size={18} aria-hidden="true" />
        <span>Rechercher</span>
        <kbd aria-hidden="true">/</kbd>
      </button>
      <button
        type="button"
        id="menu-button"
        className="menu"
        aria-expanded={open}
        aria-controls="navigation"
        onClick={() => setOpenOn(open ? undefined : pathname)}
      >
        {open ? (
          <X size={20} aria-hidden="true" />
        ) : (
          <Menu size={20} aria-hidden="true" />
        )}
        Menu
      </button>
      <nav
        id="navigation"
        aria-label="Navigation principale"
        className={open ? "open" : undefined}
      >
        <ul>
          {NAVIGATION.map(([name, path, label]) => (
            <li key={name}>
              <Link
                to={name === "compare" ? comparisonPath(selection) : path}
                aria-current={
                  page === name
                    ? "page"
                    : page === "watch" && name === "explore"
                      ? "true"
                      : undefined
                }
                onPointerEnter={() => void preload(path)}
                onClick={() => setOpenOn(undefined)}
              >
                {label}
                {name === "compare" && selection.length > 0 && (
                  <small>
                    {selection.length}
                    <span className="sr"> dans la sélection</span>
                  </small>
                )}
              </Link>
            </li>
          ))}
        </ul>
      </nav>
    </header>
  );
}

const never = () => () => undefined;
const today = () => new Date().toISOString().slice(0, 10);

/** Unknown while prerendering: the age of the survey depends on the day of the visit, not of the publication. */
function StaleWarning({ day }: { day: string }) {
  const visit = useSyncExternalStore(never, today, () => undefined);
  if (!visit || !isStale(day, visit)) return null;
  return (
    <div className="wrap stale" role="status">
      <Notice kind="warning">
        Relevé ancien : les données datent du {date(day)}, il y a{" "}
        {plural(ageInDays(day, visit), "jour")}. L’actualisation quotidienne est
        interrompue ou en retard.
      </Notice>
    </div>
  );
}

function Footer({ manifest }: { manifest?: Manifest }) {
  return (
    <footer className="wrap">
      <div className="columnsFoot">
        <div>
          <strong className="wordmark">CADRAN</strong>
          <p>
            Observatoire indépendant des prix et des références horlogères.
            Projet personnel de Data Engineering d’Antonin CAVORY--DUPUIS.
          </p>
        </div>
        <nav aria-label="Pied de page">
          <strong>Le site</strong>
          <ul>
            {NAVIGATION.slice(1).map(([name, path, label]) => (
              <li key={name}>
                <Link to={path}>{label}</Link>
              </li>
            ))}
          </ul>
        </nav>
        <div>
          <strong>Le projet</strong>
          <ul>
            <li>
              <External href={REPOSITORY}>Code source</External>
            </li>
            <li>
              <Link to="/methodologie#donnees">Télécharger les données</Link>
            </li>
            <li>
              <Link to="/methodologie#limites">Limites</Link>
            </li>
            <li>
              <Link to="/mentions-legales">Mentions légales</Link>
            </li>
          </ul>
        </div>
        <div>
          <strong>Les sources</strong>
          <ul>
            {manifest?.sources.map((s) => (
              <li key={s.source_id}>
                <External href={s.terms_url}>{s.provider}</External>{" "}
                <small>{s.license}</small>
              </li>
            ))}
          </ul>
        </div>
      </div>
      {manifest && (
        <p>
          Relevé du {date(manifest.data_as_of)}. Calcul du{" "}
          {dateTime(manifest.generated_at)}. Site publié le{" "}
          {dateTime(manifest.published_at)}. Un prix conseillé ou affiché
          concerne une montre neuve : ce n’est ni une vente conclue, ni une cote
          d’occasion.
        </p>
      )}
    </footer>
  );
}

export function Layout({ children }: { children: ReactNode }) {
  const page = matchPage(useLocation().pathname).name;
  const [searching, setSearching] = useState(false);
  const search = useCallback(() => setSearching(true), []);
  const close = useCallback(() => setSearching(false), []);
  useSearchShortcut(search);
  const resource = useResources(["manifest"]);
  const manifest = resource.state === "ready" ? resource.data[0] : undefined;
  return (
    <>
      <a className="skip" href="#contenu">
        Aller au contenu
      </a>
      <Header page={page} day={manifest?.data_as_of} search={search} />
      {manifest && <StaleWarning day={manifest.data_as_of} />}
      <main id="contenu" tabIndex={-1}>
        {children}
      </main>
      <Footer manifest={manifest} />
      {(page === "explore" || page === "watch") && <CompareTray />}
      {searching && <SearchDialog close={close} />}
    </>
  );
}
