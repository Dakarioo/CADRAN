import { render } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, useLocation } from "react-router";
import { App } from "../../src/app/App";

let address = "";
function Address() {
  const { pathname, search } = useLocation();
  address = pathname + search;
  return null;
}
/** The whole application, at one address, with the files of the snapshot. */
export function open(path: string) {
  render(
    <MemoryRouter initialEntries={[path]}>
      <App />
      <Address />
    </MemoryRouter>,
  );
  return userEvent.setup();
}
export const currentAddress = () => address;
export const flat = (text: string | null | undefined) =>
  (text ?? "").replace(/[\u00a0\u202f]/g, " ");
