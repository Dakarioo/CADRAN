import { X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { useResources } from "../data/store";
import { TextLink } from "./Links";
import { Notice } from "./States";
import { WatchPicker } from "./WatchPicker";

const KEY = "cadran.raccourci";
const isEnabled = () => {
  try {
    return localStorage.getItem(KEY) !== "non";
  } catch {
    return true;
  }
};

/** « / » opens the search. A shortcut made of one character must be possible to switch off (WCAG 2.1.4). */
export function useSearchShortcut(open: () => void) {
  useEffect(() => {
    function onKeyDown(event: KeyboardEvent) {
      const target = event.target as HTMLElement;
      if (
        event.key !== "/" ||
        event.ctrlKey ||
        event.metaKey ||
        event.altKey ||
        target.closest?.("input, select, textarea, [contenteditable]") ||
        document.querySelector("dialog[open]") ||
        !isEnabled()
      )
        return;
      event.preventDefault();
      open();
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open]);
}

export function SearchDialog({ close }: { close: () => void }) {
  const dialog = useRef<HTMLDialogElement>(null);
  const navigate = useNavigate();
  const resource = useResources(["catalogue"]);
  const [shortcut, setShortcut] = useState(isEnabled);
  useEffect(() => {
    const element = dialog.current!;
    element.showModal();
    return () => element.close();
  }, []);
  const ready = resource.state === "ready";
  useEffect(() => {
    if (ready) dialog.current?.querySelector("input")?.focus();
  }, [ready]);
  const goTo = (path: string) => {
    close();
    void navigate(path);
  };
  return (
    <dialog
      ref={dialog}
      className="search"
      aria-labelledby="search-title"
      onClose={close}
    >
      <div className="sectionTitle">
        <h2 id="search-title">Rechercher une montre</h2>
        <button
          type="button"
          className="square"
          aria-label="Fermer"
          onClick={close}
        >
          <X size={20} aria-hidden="true" />
        </button>
      </div>
      {ready ? (
        <WatchPicker
          label="Marque, modèle ou référence"
          watches={resource.data[0].watches}
          onPick={(watch) => goTo(`/montres/${watch.watch_id}`)}
          onSubmit={(query) => goTo(`/explorer?q=${encodeURIComponent(query)}`)}
        >
          {(query) => (
            // A click on the link changes the page: the dialog must not stay in front of it.
            // oxlint-disable-next-line jsx-a11y/click-events-have-key-events, jsx-a11y/no-static-element-interactions
            <div
              onClick={(e) => (e.target as HTMLElement).closest("a") && close()}
            >
              <TextLink
                to={
                  query
                    ? `/explorer?q=${encodeURIComponent(query)}`
                    : "/explorer"
                }
              >
                {query
                  ? "Tous les résultats dans le catalogue"
                  : "Parcourir le catalogue"}
              </TextLink>
            </div>
          )}
        </WatchPicker>
      ) : resource.state === "error" ? (
        <Notice kind="warning">
          Le catalogue n’a pas pu être lu.{" "}
          <button type="button" className="inline" onClick={resource.retry}>
            Réessayer
          </button>
        </Notice>
      ) : (
        <p role="status">Lecture du catalogue</p>
      )}
      <label className="check">
        <input
          type="checkbox"
          checked={shortcut}
          onChange={(e) => {
            setShortcut(e.target.checked);
            try {
              localStorage.setItem(KEY, e.target.checked ? "oui" : "non");
            } catch {
              // Storage refused: the choice lasts until the page is closed.
            }
          }}
        />
        Ouvrir la recherche avec la touche /
      </label>
    </dialog>
  );
}
