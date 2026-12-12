// Render every SVG in out/ to PNG (transparent where the SVG has no background).
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { readdirSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const dir = path.join(path.dirname(fileURLToPath(import.meta.url)), 'out');
const scale = { 'nexora_icon.svg': 1, 'nexora_avatar.svg': 1 };
const browser = await chromium.launch();
for (const f of readdirSync(dir).filter(f => f.endsWith('.svg'))) {
  const src = readFileSync(path.join(dir, f), 'utf8');
  const [, w, h] = src.match(/viewBox="0 0 ([\d.]+) ([\d.]+)"/).map(Number);
  const page = await browser.newPage({ viewport: { width: Math.ceil(w), height: Math.ceil(h) }, deviceScaleFactor: scale[f] ?? 2 });
  await page.setContent(`<html><body style="margin:0;background:transparent">${src}</body></html>`);
  await page.locator('svg').screenshot({ path: path.join(dir, f.replace('.svg', '.png')), omitBackground: true });
  await page.close();
  console.log('png', f);
}
await browser.close();
