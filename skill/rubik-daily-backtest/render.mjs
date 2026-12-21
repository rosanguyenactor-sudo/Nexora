// Kết xuất video: node render.mjs [--stills 1,5,10] [--fps 30] [--out video.mp4]
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import { spawn } from 'node:child_process';
import { writeFileSync, mkdirSync } from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const dir = path.dirname(fileURLToPath(import.meta.url));
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const fps = +arg('--fps', 30);
const out = arg('--out', path.join(dir, 'build', 'video_silent.mp4'));
const stills = arg('--stills', null);

const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 1080, height: 1920 }, deviceScaleFactor: 1 });
page.on('console', m => { if (m.type() === 'error') console.error('console:', m.text()); });
page.on('pageerror', e => console.error('pageerror:', e.message));
await page.goto('file://' + path.join(dir, 'index.html'));
await page.waitForFunction(() => window.READY === true, null, { timeout: 60000 });
console.log('summary', JSON.stringify(await page.evaluate(() => window.EVENTS)));

const grab = t => page.evaluate(t => { window.render(t); return document.getElementById('c').toDataURL('image/jpeg', 0.94); }, t);

if (stills) {
  mkdirSync(path.join(dir, 'build'), { recursive: true });
  for (const s of stills.split(',')) {
    const b64 = (await grab(+s)).split(',')[1];
    writeFileSync(path.join(dir, 'build', `still_${s}.jpg`), Buffer.from(b64, 'base64'));
  }
  await browser.close();
  process.exit(0);
}

mkdirSync(path.dirname(out), { recursive: true });
const dur = await page.evaluate(() => window.DURATION);
writeFileSync(path.join(dir, 'build', 'events.json'), JSON.stringify(await page.evaluate(() => window.EVENTS)));
const n = Math.round(dur * fps);
const ff = spawn('ffmpeg', ['-y', '-v', 'error', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', String(fps), '-i', '-',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], { stdio: ['pipe', 'inherit', 'inherit'] });
const t0 = Date.now();
for (let i = 0; i < n; i++) {
  const b64 = (await grab(i / fps)).split(',')[1];
  if (!ff.stdin.write(Buffer.from(b64, 'base64'))) await new Promise(r => ff.stdin.once('drain', r));
  if (i % 150 === 0) console.log(`frame ${i}/${n} ${((Date.now() - t0) / 1000).toFixed(1)}s`);
}
ff.stdin.end();
await new Promise(r => ff.on('close', r));
await browser.close();
console.log('done', out, ((Date.now() - t0) / 1000).toFixed(1) + 's');
