import { screen } from "@testing-library/react";
import { expect, it, vi } from "vitest";
import { load } from "../../src/data/store";
import { open } from "./render";

it("affiche la page dont le code arrive entre le rendu et l’effet", async () => {
  // Seen in Firefox: the page stayed on « Chargement ».
  const pages = await import("../../src/app/pages");
  await pages.loadPage("legal");
  // Files already read: nothing else will render the page again.
  await load("manifest");
  await load("catalogue");
  const real = pages.pageComponent;
  let first = true;
  vi.spyOn(pages, "pageComponent").mockImplementation((name) => {
    if (name !== "legal" || !first) return real(name);
    first = false;
    return undefined;
  });
  open("/mentions-legales");
  expect(
    await screen.findByRole("heading", { level: 1, name: "Mentions légales" }),
  ).toBeTruthy();
});
