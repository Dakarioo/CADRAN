import { CircleSlash, Clock3, RotateCcw, TriangleAlert } from "lucide-react";
import type { ReactNode } from "react";
import type { Resources, ResourceKey } from "../data/store";
import type { DataErrorKind } from "../data/validate";
import { TextLink } from "./Links";

const ERRORS: Record<
  DataErrorKind,
  { title: string; text: string; retry?: boolean }
> = {
  network: {
    title: "Relevé indisponible",
    text: "Les données n’ont pas pu être téléchargées. Aucune valeur de remplacement n’est affichée.",
    retry: true,
  },
  not_found: {
    title: "Référence introuvable",
    text: "Cette référence n’existe pas dans le catalogue vérifié, ou elle en a été retirée.",
  },
  invalid: {
    title: "Relevé illisible",
    text: "Le fichier reçu n’a pas la structure attendue. Il est écarté en entier.",
    retry: true,
  },
  incompatible: {
    title: "Version incompatible",
    text: "Le relevé a été publié pour une autre version du site. Rechargez la page.",
  },
  synthetic: {
    title: "Données refusées",
    text: "Le fichier reçu est un fichier de démonstration. CADRAN n’affiche que des données réelles.",
  },
};

/** What a page shows while its files are being read, or when one of them cannot be used. */
export function Pending({
  resource,
}: {
  resource: Exclude<Resources<readonly ResourceKey[]>, { state: "ready" }>;
}) {
  if (resource.state === "loading")
    return (
      <div className="wrap page pending" role="status">
        <p className="kicker">Lecture du relevé</p>
      </div>
    );
  const { title, text, retry } = ERRORS[resource.error.kind];
  return (
    <div className="wrap page">
      <div className="empty" role="alert">
        <TriangleAlert size={26} aria-hidden="true" />
        <h1>{title}</h1>
        <p>{text}</p>
        <p className="mono">{resource.error.message}</p>
        <div className="actions">
          {retry && (
            <button type="button" className="primary" onClick={resource.retry}>
              Réessayer <RotateCcw size={16} aria-hidden="true" />
            </button>
          )}
          <TextLink to="/explorer">Catalogue</TextLink>
        </div>
      </div>
    </div>
  );
}

const ICONS = {
  waiting: Clock3,
  refused: CircleSlash,
  warning: TriangleAlert,
};

/** Absence, limit or refusal, in words. Never replaced by a zero or an estimate. */
export function Notice({
  kind = "waiting",
  children,
}: {
  kind?: keyof typeof ICONS;
  children: ReactNode;
}) {
  const Icon = ICONS[kind];
  return (
    <div className={`notice ${kind}`}>
      <Icon size={20} aria-hidden="true" />
      <div>{children}</div>
    </div>
  );
}
