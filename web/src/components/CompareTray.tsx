import { X } from "lucide-react";
import {
  comparisonPath,
  MIN_COMPARED,
  select,
  toggle,
  useSelection,
} from "../features/comparison";
import { useResources } from "../data/store";
import { plural } from "../utils/format";
import { TextLink } from "./Links";
import { watchName } from "./WatchRow";

/** Reminder of the selection, at the bottom of the pages where a watch can be added. */
export function CompareTray() {
  const selection = useSelection();
  const resource = useResources(["catalogue"]);
  if (!selection.length || resource.state !== "ready") return null;
  const watches = selection.flatMap(
    (id) => resource.data[0].watches.find((w) => w.watch_id === id) ?? [],
  );
  return (
    <aside className="tray" aria-label="Sélection du comparateur">
      <div className="wrap">
        <strong role="status">
          {plural(watches.length, "montre à comparer", "montres à comparer")}
        </strong>
        <ul>
          {watches.map((w) => (
            <li key={w.watch_id}>
              <span className="mono">{w.reference}</span>
              <button
                type="button"
                className="square"
                aria-label={`Retirer ${watchName(w)}`}
                onClick={() => toggle(w.watch_id)}
              >
                <X size={15} aria-hidden="true" />
              </button>
            </li>
          ))}
        </ul>
        {watches.length >= MIN_COMPARED ? (
          <TextLink to={comparisonPath(selection)} primary>
            Comparer
          </TextLink>
        ) : (
          <span className="note">Ajoutez une deuxième montre</span>
        )}
        <button type="button" className="inline" onClick={() => select([])}>
          Vider
        </button>
      </div>
    </aside>
  );
}
