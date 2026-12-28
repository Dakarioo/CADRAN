// The tests read the versioned snapshot of real data, never public/data: their result does not depend on
// the survey of the day. The contracts are tested apart, in exports.test.mjs.
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import {
  EXPORT_NAMES,
  REPOSITORY,
  loadExports,
} from "../scripts/lib/exports.mjs";
import { writeSiteData } from "../scripts/lib/site-data.mjs";

export default function setup() {
  const directory = join(REPOSITORY, "reports/phase_03/exports");
  const now = new Date("2026-12-28T20:00:00Z");
  const granted = (sourceId) => ({
    permission_status: "granted",
    public_aggregation_allowed: "granted",
    public_display_allowed: "granted",
    expires_at: null,
    license: LICENCES[sourceId],
  });
  const LICENCES = Object.fromEntries(
    loadSources(directory).map((s) => [s.source_id, s.license]),
  );
  const documents = loadExports(directory, now, granted);
  writeSiteData(
    fileURLToPath(new URL("../node_modules/.cache/cadran/", import.meta.url)),
    { documents, directory, origin: { kind: "repository", run_id: null } },
    { now, commit: null },
  );
}

function loadSources(directory) {
  return EXPORT_NAMES.flatMap(
    (name) =>
      JSON.parse(readFileSync(join(directory, `${name}.json`), "utf8")).sources,
  );
}
