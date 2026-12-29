// Chooses the most recent valid set of exports and writes public/data.
//
//   node scripts/prepare-data.mjs [--from kind=directory]... [--require kind] [--run id]
//                                 [--allow-failed-sources] [--accept-shorter-history] [--dry-run]
//
// Kinds: daily_run (artifact of the daily workflow), live_site (files now online), local (this computer),
// repository (versioned snapshot, used only without any other valid set). A required set that is missing or
// invalid stops the publication.
// --allow-failed-sources publishes the withdrawal of a source even when another one is out of order.
import { execFileSync } from "node:child_process";
import { existsSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { parseArgs } from "node:util";
import {
  REPOSITORY,
  failedSources,
  loadExports,
  lostHistory,
} from "./lib/exports.mjs";
import { writeSiteData } from "./lib/site-data.mjs";

const { values } = parseArgs({
  options: {
    from: { type: "string", multiple: true },
    require: { type: "string" },
    run: { type: "string" },
    "allow-failed-sources": { type: "boolean" },
    "accept-shorter-history": { type: "boolean" },
    "dry-run": { type: "boolean" },
  },
});
const specifications = values.from ?? [
  `local=${join(REPOSITORY, "data/exports/public")}`,
  `repository=${join(REPOSITORY, "reports/phase_05/exports")}`,
];
const now = new Date();
const valid = [];
for (const specification of specifications) {
  const [kind, directory] = specification.split(/=(.*)/s);
  if (!existsSync(join(directory, "market_overview.json"))) {
    console.log(`${kind} : absent`);
  } else {
    try {
      const documents = loadExports(directory, now);
      // The daily run also leaves its files after a failure. They are published only if every price and rate
      // was read.
      const failed =
        kind === "daily_run" ? failedSources(documents.pipeline_status) : [];
      if (failed.length && !values["allow-failed-sources"])
        throw new Error(`collecte en échec : ${failed.join(", ")}`);
      const moment = documents.market_overview.generated_at;
      console.log(`${kind} : valide, calcul du ${moment}`);
      valid.push({
        documents,
        directory,
        moment,
        origin: {
          kind,
          run_id: kind === "daily_run" ? (values.run ?? null) : null,
        },
      });
      continue;
    } catch (error) {
      console.log(`${kind} : refusé. ${error.message}`);
    }
  }
  if (kind === values.require) {
    console.error(
      `Publication arrêtée : ${kind} est obligatoire. Le site en ligne reste inchangé.`,
    );
    process.exit(1);
  }
}
if (!valid.length) {
  console.error("Publication arrêtée : aucun relevé valide.");
  process.exit(1);
}
// A run on an empty database also succeeds. It must not empty the site: a source may lose its watches only
// when its contract is withdrawn, and then every set that still shows them has been refused above.
const size = ({ documents }) =>
  documents.market_overview.data.totals.priced_watches;
const largest = Math.max(...valid.map(size));
const online = valid.find((set) => set.origin.kind === "live_site");
const complete = valid.filter((set) => {
  if (size(set) * 2 < largest) {
    console.log(
      `${set.origin.kind} : refusé. ${size(set)} montres avec prix, contre ${largest} dans un autre relevé valide`,
    );
    return false;
  }
  // A base that started again from nothing would erase dates already published.
  const lost =
    set.origin.kind === "daily_run" && online
      ? lostHistory(online.documents, set.documents)
      : [];
  if (lost.length && !values["accept-shorter-history"]) {
    console.log(
      `${set.origin.kind} : refusé. Historique plus court qu’en ligne : ${lost.join(", ")}`,
    );
    return false;
  }
  return true;
});
if (values.require && !complete.some((s) => s.origin.kind === values.require)) {
  console.error(
    `Publication arrêtée : ${values.require} est moins complet que le site. Le site en ligne reste inchangé.`,
  );
  process.exit(1);
}
// The versioned snapshot follows its own history, on another computer: it is a last resort, whatever its date.
const automatic = complete.filter((set) => set.origin.kind !== "repository");
// Data never goes back in time: an older set cannot replace a more recent one.
const chosen = (automatic.length ? automatic : complete).reduce((a, b) =>
  b.moment > a.moment ? b : a,
);
console.log(`Retenu : ${chosen.origin.kind}.`);
if (values["dry-run"]) process.exit();
let commit = process.env.GITHUB_SHA ?? null;
if (!commit) {
  try {
    commit = execFileSync("git", ["rev-parse", "HEAD"], {
      encoding: "utf8",
    }).trim();
  } catch {
    commit = null;
  }
}
const output = fileURLToPath(new URL("../public/data/", import.meta.url));
const watches = writeSiteData(output, chosen, { now, commit });
console.log(`${watches.length} fiches écrites.`);
