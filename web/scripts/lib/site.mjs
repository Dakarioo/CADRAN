/** The only place that knows where the site lives. For a custom domain: CADRAN_SITE_URL=https://example.org/ */
export const siteUrl = new URL(
  process.env.CADRAN_SITE_URL ?? "https://dakarioo.github.io/CADRAN/",
);
if (!siteUrl.pathname.endsWith("/")) siteUrl.pathname += "/";
export const base = siteUrl.pathname;
export const absolute = (path) =>
  new URL(path.replace(/^\//, ""), siteUrl).href;
