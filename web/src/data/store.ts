// One cache for every file of data/. A file is read once, checked, then shared by the pages.
import { useEffect, useSyncExternalStore } from "react";
import type { Exports } from "../types/exports";
import type { Catalogue, ExportName, Manifest, WatchFile } from "../types/site";
import { DataError, validate } from "./validate";

export type ResourceKey =
  "manifest" | "catalogue" | `montres/${string}` | `exports/${ExportName}`;
export type ResourceOf<K extends ResourceKey> = K extends "manifest"
  ? Manifest
  : K extends "catalogue"
    ? Catalogue
    : K extends `exports/${infer N extends ExportName}`
      ? Exports[N]
      : WatchFile;

type Entry =
  | { state: "loading"; promise: Promise<void> }
  | { state: "ready"; data: unknown }
  | { state: "error"; error: DataError };

const entries = new Map<ResourceKey, Entry>();
const listeners = new Set<() => void>();
let version = 0;

function put(key: ResourceKey, entry: Entry) {
  entries.set(key, entry);
  version++;
  for (const listener of listeners) listener();
}

/**
 * Addresses of a file, best first. Each publication has its own folder, named in its pages: a page never mixes
 * two publications, whatever the host keeps in its cache. The second address always holds the latest one.
 */
export function resourceUrls(key: string): string[] {
  const { release, files } = document.documentElement.dataset;
  const base = `${import.meta.env.BASE_URL}data/`;
  const latest = `${base}${key}.json${release ? `?v=${encodeURIComponent(release)}` : ""}`;
  return files ? [`${base}releases/${files}/${key}.json`, latest] : [latest];
}

async function read(key: ResourceKey): Promise<unknown> {
  let response: Response | undefined;
  for (const url of resourceUrls(key)) {
    try {
      response = await fetch(url, { signal: AbortSignal.timeout(15_000) });
    } catch {
      throw new DataError("network", "Le relevé n’a pas pu être téléchargé.");
    }
    // The folder of an old page may be gone: the latest publication answers instead.
    if (response.status !== 404) break;
  }
  if (!response || response.status === 404)
    throw new DataError("not_found", `${key} n’existe pas.`);
  if (!response.ok)
    throw new DataError("network", `Le serveur a répondu ${response.status}.`);
  let document: unknown;
  try {
    document = await response.json();
  } catch {
    throw new DataError(
      "invalid",
      `${key} n’est pas un document JSON lisible.`,
    );
  }
  return validate(key, document);
}

/** Never rejects: the outcome, good or bad, is in the store. */
export function load(key: ResourceKey): Promise<void> {
  const entry = entries.get(key);
  if (entry?.state === "loading") return entry.promise;
  if (entry) return Promise.resolve();
  const promise = read(key).then(
    (data) => put(key, { state: "ready", data }),
    (error: unknown) =>
      put(key, {
        state: "error",
        error:
          error instanceof DataError
            ? error
            : new DataError("invalid", String(error)),
      }),
  );
  entries.set(key, { state: "loading", promise });
  return promise;
}

export function retry(keys: readonly ResourceKey[]) {
  for (const key of keys) {
    if (entries.get(key)?.state !== "error") continue;
    entries.delete(key);
    void load(key);
  }
  version++;
  for (const listener of listeners) listener();
}

/** For the prerendering, which reads the files from the disk, and for tests. */
export function seed(key: ResourceKey, document: unknown) {
  put(key, { state: "ready", data: validate(key, document) });
}
export function reset() {
  entries.clear();
}

export type Resources<K extends readonly ResourceKey[]> =
  | { state: "loading" }
  | { state: "error"; error: DataError; retry: () => void }
  | { state: "ready"; data: { [I in keyof K]: ResourceOf<K[I]> } };

const subscribe = (listener: () => void) => {
  listeners.add(listener);
  return () => listeners.delete(listener);
};
const current = () => version;

export function useResources<const K extends readonly ResourceKey[]>(
  keys: K,
): Resources<K> {
  useSyncExternalStore(subscribe, current, current);
  const signature = keys.join(" ");
  useEffect(() => {
    for (const key of signature.split(" ")) void load(key as ResourceKey);
  }, [signature]);
  const found = keys.map((key) => entries.get(key));
  for (const entry of found)
    if (entry?.state === "error")
      return { state: "error", error: entry.error, retry: () => retry(keys) };
  if (!found.every((entry) => entry?.state === "ready"))
    return { state: "loading" };
  return {
    state: "ready",
    data: found.map((entry) => (entry as { data: unknown }).data) as {
      [I in keyof K]: ResourceOf<K[I]>;
    },
  };
}

/** What has already been read, without asking for anything. */
export function peek<K extends ResourceKey>(key: K): ResourceOf<K> | undefined {
  const entry = entries.get(key);
  return entry?.state === "ready" ? (entry.data as ResourceOf<K>) : undefined;
}

export const statesOf = (keys: readonly ResourceKey[]) =>
  keys.map((key) => entries.get(key)?.state);

/**
 * True when every file comes from the publication that wrote the page. A page kept open or in a cache longer
 * than its folder reads the files of a later one.
 */
export function sameRelease(
  keys: readonly ResourceKey[],
  release: string | undefined,
): boolean {
  const dated = (key: ResourceKey) => {
    const entry = entries.get(key);
    return entry?.state === "ready" ? (entry.data as Manifest) : undefined;
  };
  const manifest = dated("manifest");
  return (
    manifest !== undefined &&
    manifest.published_at === release &&
    keys.every((key) => dated(key)?.generated_at === manifest.generated_at)
  );
}
