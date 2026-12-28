import { defineConfig } from "vite";
export default defineConfig({
  server: { host: "127.0.0.1", port: 5404, fs: { allow: [".", "../assets"] } },
  build: { assetsInlineLimit: 0 },
});
