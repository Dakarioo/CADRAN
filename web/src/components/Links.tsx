import { ArrowRight, ArrowUpRight } from "lucide-react";
import type { ReactNode } from "react";
import { Link } from "react-router";
import { preload } from "../app/pages";

/** Text link with the arrow of Phase 04A. The page is read ahead as soon as the link is aimed at. */
export function TextLink({
  to,
  children,
  primary = false,
}: {
  to: string;
  children: ReactNode;
  primary?: boolean;
}) {
  const ahead = () => void preload(to.split(/[?#]/)[0]!);
  return (
    <Link
      className={primary ? "primary" : "textlink"}
      to={to}
      onPointerEnter={ahead}
      onFocus={ahead}
    >
      {children} <ArrowRight size={primary ? 18 : 16} aria-hidden="true" />
    </Link>
  );
}

/** A diagonal arrow always means that the reader leaves CADRAN. */
export function External({
  href,
  children,
}: {
  href: string;
  children: ReactNode;
}) {
  return (
    <a className="external" href={href} rel="external">
      {children}
      {/* Word joiner, inside an element that does not wrap: the arrow never starts a line alone. */}
      <span className="joined">
        {"\u2060"}
        <ArrowUpRight size={14} aria-hidden="true" />
      </span>
      <span className="sr"> (site externe)</span>
    </a>
  );
}
