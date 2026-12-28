import { defineConfig } from "@playwright/test";
export default defineConfig({
  testDir: "tests",
  fullyParallel: true,
  workers: 3,
  timeout: 60000,
  reporter: "list",
  use: {
    baseURL: "http://127.0.0.1:5414",
    browserName: "chromium",
    locale: "fr-FR",
  },
  webServer: {
    command: "npm run preview -- --host 127.0.0.1 --port 5414 --strictPort",
    url: "http://127.0.0.1:5414",
  },
});
