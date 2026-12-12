// Render the PnL card to PNG: node render_pnl.mjs --logo assets/token_beat.png --symbol BEAT --out pnl.png
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { writeFileSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const qs = new URLSearchParams();
if (arg('--logo')) qs.set('logo', arg('--logo'));
if (arg('--symbol')) qs.set('symbol', arg('--symbol'));
const out = arg('--out', path.join(dir, 'pnl.png'));

const browser = await chromium.launch({ args: ['--allow-file-access-from-files'] });
const page = await browser.newPage({ viewport: { width: 1080, height: 1350 }, deviceScaleFactor: 1 });
page.on('pageerror', e => console.error('pageerror:', e.message));
await page.goto('file://' + path.join(dir, 'pnl.html') + '?' + qs.toString());
await page.waitForFunction(() => window.READY === true, null, { timeout: 60000 });
console.log('pnl', JSON.stringify(await page.evaluate(() => window.PNL)));
const b64 = await page.evaluate(() => document.getElementById('c').toDataURL('image/png').split(',')[1]);
writeFileSync(out, Buffer.from(b64, 'base64'));
await browser.close();
console.log('wrote', out);
