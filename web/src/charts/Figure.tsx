import type { ReactNode } from "react";

/** Every figure carries its title, unit, population, source and date: nothing is left to the page around it. */
export function Figure({
  number,
  topic,
  title,
  children,
  source,
  note,
  level = 2,
}: {
  number: number;
  topic: string;
  title: string;
  children: ReactNode;
  /** Source, date and population, always shown under the figure. */
  source: ReactNode;
  note?: ReactNode;
  level?: 2 | 3;
}) {
  const Title = level === 2 ? "h2" : "h3";
  return (
    <section className="figure">
      <p className="kicker">
        Fig. {String(number).padStart(2, "0")} <span aria-hidden="true">/</span>{" "}
        {topic}
      </p>
      <Title>{title}</Title>
      {children}
      {note && <p className="note">{note}</p>}
      <p className="note source">{source}</p>
    </section>
  );
}

export function Table({
  caption,
  head,
  children,
}: {
  caption: string;
  head: readonly string[];
  children: ReactNode;
}) {
  return (
    // A region that scrolls must be reachable with the keyboard.
    // oxlint-disable-next-line jsx-a11y/no-noninteractive-tabindex
    <div className="scroll" tabIndex={0} role="region" aria-label={caption}>
      <table>
        <caption>{caption}</caption>
        <thead>
          <tr>
            {head.map((title) => (
              <th key={title} scope="col">
                {title}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>{children}</tbody>
      </table>
    </div>
  );
}

/** The values of a figure, for those who prefer reading them or cannot see it. */
export function Values({
  label = "Valeurs du graphique",
  children,
}: {
  label?: string;
  children: ReactNode;
}) {
  return (
    <details className="values">
      <summary>{label}</summary>
      {children}
    </details>
  );
}
