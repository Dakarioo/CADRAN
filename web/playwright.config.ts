import { defineConfig, devices } from "@playwright/test";

const PORT = 5534;
// CADRAN_LIVE_URL runs the same scenarios on the published site.
const live = process.env.CADRAN_LIVE_URL;

const desktop = { width: 1440, height: 900 };
// Run by hand: CADRAN_BROWSERS=tous. In WebKit, Tab skips the links, as Safari does by default: the scenario
// about the skip link fails there.
const others = [
  {
    name: "firefox",
    use: { ...devices["Desktop Firefox"], viewport: desktop },
    testIgnore: /mobile/,
  },
  {
    name: "webkit",
    use: { ...devices["Desktop Safari"], viewport: desktop },
    testIgnore: /mobile/,
  },
  { name: "iphone", use: devices["iPhone 15"], testMatch: /mobile/ },
];

export default defineConfig({
  testDir: "tests/e2e",
  fullyParallel: true,
  forbidOnly: Boolean(process.env.CI),
  retries: process.env.CI ? 1 : 0,
  reporter: process.env.CI ? [["list"], ["html", { open: "never" }]] : "list",
  timeout: 30_000,
  use: {
    baseURL: live ?? `http://127.0.0.1:${PORT}/CADRAN/`,
    locale: "fr-FR",
    timezoneId: "Europe/Paris",
    trace: "retain-on-failure",
  },
  projects: [
    {
      name: "ordinateur",
      use: {
        ...devices["Desktop Chrome"],
        viewport: { width: 1440, height: 900 },
      },
      testIgnore: /mobile/,
    },
    {
      name: "telephone",
      use: { ...devices["Pixel 7"], viewport: { width: 390, height: 844 } },
      testMatch: /mobile/,
    },
    ...(process.env.CADRAN_BROWSERS === "tous" ? others : []),
  ],
  webServer: live
    ? undefined
    : {
        command: `node scripts/serve.mjs --port ${PORT}`,
        url: `http://127.0.0.1:${PORT}/CADRAN/`,
        reuseExistingServer: !process.env.CI,
      },
});
