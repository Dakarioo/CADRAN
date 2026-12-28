import { defineConfig } from "vitest/config";
import { base } from "./scripts/lib/site.mjs";

export default defineConfig(({ isSsrBuild }) => ({
  base,
  // Files of public/ belong to the browser build only.
  publicDir: isSsrBuild ? false : "public",
  build: {
    assetsInlineLimit: 0,
    target: "es2023",
    emptyOutDir: true,
    manifest: !isSsrBuild,
  },
  server: { host: "127.0.0.1", port: 5504 },
  test: {
    environment: "jsdom",
    include: ["tests/{unit,integration}/**/*.test.{ts,tsx,mjs}"],
    globalSetup: ["tests/global-setup.mjs"],
    setupFiles: ["tests/setup.ts"],
    testTimeout: 20_000,
    unstubGlobals: true,
  },
}));
