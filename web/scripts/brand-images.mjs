// Draws public/og.png and public/apple-touch-icon.png from the wordmark of Phase 04A. Run only when it changes:
//   node scripts/brand-images.mjs
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
const web = fileURLToPath(new URL("..", import.meta.url));
import { chromium } from "@playwright/test";
const font = (n) =>
  `data:font/woff2;base64,${readFileSync(`${web}/node_modules/${n}`).toString("base64")}`;
const mark = `<svg viewBox="0 0 48 48" fill="none" stroke="#922d45"><g stroke-width="2"><path stroke-width="3" d="M42 13a21 21 0 1 0 0 22"/><path d="M4 17h34M4 31h34M3 24h43M24 3v42M24 3c-15 7-15 35 0 42M24 3c15 7 15 35 0 42"/></g></svg>`;
const css = `@font-face{font-family:S;src:url(${font("@fontsource-variable/source-serif-4/files/source-serif-4-latin-wght-normal.woff2")});font-weight:200 900}@font-face{font-family:P;src:url(${font("@fontsource-variable/ibm-plex-sans/files/ibm-plex-sans-latin-wght-normal.woff2")});font-weight:100 700}*{box-sizing:border-box;margin:0}body{background:#fcfbf7;color:#101e33}`;
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1200, height: 630 } });
await p.setContent(`<style>${css}
.f{padding:52px 72px;height:630px;display:flex;flex-direction:column}
.m{display:flex;align-items:center;gap:20px;font:840 62px/1 S;letter-spacing:-.04em;padding-bottom:28px;border-bottom:2px solid #101e33}.m svg{width:70px}
h1{font:690 92px/1 S;letter-spacing:-.048em;margin:52px 0 0}
p{margin-top:auto;padding-top:22px;border-top:1px solid #b7bfca;font:500 27px/1.3 P;color:#455569}</style>
<div class="f"><div class="m">${mark}CADRAN</div><h1>Observer les montres.<br>Comprendre les prix.</h1><p>Observatoire des prix et des références horlogères</p></div>`);
await p.evaluate(() => document.fonts.ready);
await p.screenshot({ path: `${web}/public/og.png` });
await p.setViewportSize({ width: 180, height: 180 });
await p.setContent(
  `<style>body{margin:0;background:#fcfbf7;display:grid;place-items:center;height:180px}svg{width:128px}</style>${mark}`,
);
await p.screenshot({ path: `${web}/public/apple-touch-icon.png` });
await b.close();
