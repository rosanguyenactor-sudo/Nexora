---
name: rubik-onchain-trade-video
description: Turn a Solana wallet address (the Rubik AI bot's own wallet) and a DexScreener pair link into (1) a looping vertical video (1080x1920, 60 fps, ~18.5 s) branded "Rubik AI" that shows the wallet's real trades (scan, filter, buy, hold, take profit), English on-screen text, and (2) a RUBIK AI PnL card (1080x1350, English). Every number comes from on-chain balances. Posts to TikTok and Instagram via Metricool with a Vietnamese, link-free caption. Use for the Telegram command /wallet <dexscreener link> <wallet> on @GrokAI999_bot.
---

# Rubik AI: on-chain trade video + PnL card

Forked from the Rubik AI skill (same renderer, timeline, audio and checks), rebranded to Rubik AI.
- On-screen text and the PnL card: **English**. Video wording: "Rubik AI" traded (the wallet is the bot's own wallet).
- Social captions (TikTok, Instagram): **Vietnamese**, SEO-friendly, platform-safe, **no links**.
- Only profitable, closed positions are published (`trades.mjs` exits 1 on a loss or open position).

## Files
| File | Part |
|---|---|
| `data.js` | Verified data: trades, pool, mint, candles, SOL price |
| `index.html` | Video canvas renderer. `render(t)` draws second `t`, and `render(0)` equals `render(DURATION)` |
| `render.mjs` | Playwright → JPEG frames → ffmpeg H.264. Flags: `--stills a,b,c`, `--fps`, `--out` |
| `audio.py` | 130 BPM remix bed + SFX, seamless loop |
| `pnl.html` / `render_pnl.mjs` | PnL card: `node render_pnl.mjs --logo assets/token_x.png --symbol X --out pnl.png` |
| `assets/rubik_logo.js` | Rubik AI mark as a PNG data URL (`window.RUBIK_LOGO`) |
| `brand/` | `make_logo.py` → `rubik_icon.svg`, `render_logo.py` → `rubik_icon_512.png` + `assets/rubik_logo.js` |
| `telegram/rubik_worker.py` | Job queue, Telegram reports, caption check, publish via Make → Metricool |
| `telegram/WORKER.md` | Steps for the scheduled worker task |

## 0. Brand logo (always)
The Rubik AI mark: an isometric 3×3 Rubik cube (white/yellow/green top, red/orange left, blue/green right) on a night-blue squircle (`#1e3a8a → #0f172a → #020617`) with a neon-green rim `#14f195`.
- Video header 86 px next to the 3D "Rubik AI" wordmark; profit card 72 px; PnL card 230 px next to "RUBIK AI".
- Brand blue `#2563eb` (dark `#1e3a8a`, light `#3b82f6`); profit green `#10b981` / `#14f195`.
- To change the mark: edit `brand/make_logo.py`, run `python3 make_logo.py && python3 render_logo.py` (needs `PLAYWRIGHT_BROWSERS_PATH`).

## 1. Data
Fetch the data directly with curl. The cloud environment "Nexora" allows these hosts. In a chat session that has the Make connector, the read-only Make scenarios `AI Ops - public API fetch (read only)` and `AI Ops - Solana RPC POST (read only)` return the same data.
- **DexScreener pair:** `https://api.dexscreener.com/latest/dex/pairs/solana/<pair>`
- **GeckoTerminal 5-minute OHLCV:** `https://api.geckoterminal.com/api/v2/networks/solana/pools/<pair>/ohlcv/minute?aggregate=5&limit=1000`. It answers HTTP 429 when called too fast: wait about 30 s and retry.
- **Solana RPC:** POST JSON-RPC to `https://api.mainnet-beta.solana.com`, in this order:
  1. getTokenAccountsByOwner
  2. getSignaturesForAddress on the token account
  3. getTransaction, 4 per batch with a short pause between batches (the public RPC rate-limits)
  4. getAccountInfo on the mint

Run `node trades.mjs <pair> <wallet> --out build/trades.json`. It does steps 1–3 and the checks, and gives each trade: side, signature, blockTime, SOL before and after, token balance after (`tokenAfter`, also as `beatAfter`), and the raw wallet balances.

**Only token ↔ SOL trades count.** A trade's SOL is the wallet's SOL change in that swap transaction (native + wSOL). PNL = TOTAL SELL − TOTAL BUY. SOL moved in or out of the wallet between trades is ignored. So `solBefore`/`solAfter` are the **trade balance**: the wallet's SOL before the first trade, then moved only by each trade. The raw on-chain balances stay in `walletSolBefore`/`walletSolAfter`. `trades.mjs` exits 1 (do not publish) if tokens moved without a SOL swap, the position is open, the pair is not priced in SOL, or the result is a loss.

**Token logo:**
1. Take `info.imageUrl` from the DexScreener pair (`https://cdn.dexscreener.com/cms/images/<id>?...`).
2. Append `&format=png`.
3. Download it with curl. cdn.dexscreener.com and dd.dexscreener.com are on the environment allowlist.
4. Save it as `assets/token_<ticker>.png`.

Never build a proxy scenario that returns file bytes.

## 2. Timeline: 10 bars at 130 BPM = 18.46 s
One beat is 0.4615 s and one bar is 1.846 s.

`T = { lock: BAR+2·BEAT, filter: 2·BAR, pass: 2·BAR+3·BEAT, buy: 3·BAR, init: 4·BAR, hold: 5·BAR, take: 7·BAR, card: 8·BAR, loop: DUR−2·BEAT }`

| Bars | Stage | Picture | Camera (main stage only) | Sound |
|---|---|---|---|---|
| 0–1 | Scan (hook) | 3D perspective radar. The mint address decodes letter by letter, and a light beam rises on lock. Glass plate "AI SCANNING" at y≈590 | Drift, then a 1.3× push-in on lock | Full beat from frame 1, arp, glitch, zap + ding on lock |
| 2 | Filter | 6 checks tick on the 16th-note grid; a "6/6 PASSED" stamp lands on beat 4 | Gentle dolly-in | Rising ticks, stamp impact |
| 3–4 | Buy | 3D candles, BUY marker and the swap card (see 2a). Plate "BUY" at y≈540 | 1.3× punch-zoom on the midpoint between the BUY marker and the swap card, so neither is cropped | Impact, laser, coin, crash, chop riff |
| 5–6 | Hold | Time-lapse to the exit while the holding value grows | Slow push | Build: filter sweep, riser, snare roll, and a 1/8-note silence before the drop. Chant "hey" on beats 1 and 3 of bars 7–8 |
| 7 | Take profit | 6 sells, one every 8th note, while the balance counts up. Plate "TAKE PROFIT" at y≈960 | Shake on the drop, 1.3× zoom on the sell cluster | DROP: a big "hey" one beat before, then impact, crash and sub; coin + laser on each sell |
| 8–9 | Profit card → loop | The card flips in, then tilts while two light sweeps cross it. In the last 2 beats the card flips out and the radar returns to its frame-0 state | Static, then pull back | Shimmer, coin cascade, reverse cymbal into bar 0 |

### 2a. Swap card (fills the BUY moment)
- **Position:** to the right of the chart, `{x:476, y:MP.y+190, w:306, h:280}`.
- **At BUY:** shows `SWAP CONFIRMED −4.0208 SOL ↓ +8.74M BEAT ✓`. The token amount counts up.
- **At `T.init`:** flips to `INITIALS OUT −4.25M BEAT ↓ +4.8756 SOL · Cost recovered ✓`.
- **At `T.hold`:** fades out.

## 3. Layout and platform safe zones (1080×1920)
**Safe zone:** `SAFE = {x0:60, x1:944, y0:210, y1:1530}`. All key information stays inside it. The areas outside it are covered by:
- the TikTok, Reels and Shorts buttons on the right (136 px);
- the caption, music and username at the bottom (390 px);
- the status bar and tabs at the top (210 px).

**Header** (opaque band, y 0–396, fixed HUD):
- logo 86 px, brand 56 px in 3D, "AI on-chain scanner" 30 px
- clock 48 px, pills 28 px
- **No wallet address in the header.**

**Main stage:** `MP = {x:60, y:404, w:884, h:706}`.
- Chart area: `CH = {x0:184, x1:790, y0:MP.y+176, y1:MP.y+612}`.
- This is the only layer the camera zooms or moves.

**Transaction feed:** `LP = {x:60, y:1130, w:884, h:400}`.
- Drawn in screen space: it is never zoomed and gets only half the shake.
- Title row: the wallet address in mono 28 px.
- Each row has two lines:
  - line 1: badge, time (32 px), ±SOL (40 px)
  - line 2: token delta (28 px), signature (28 px, purple)

**Ticker band** at y≈1626:
- Outside the safe zone, so it is decorative only.
- Scrolls with a period that fits the loop: `off = ((t/DUR)·2·P) % P`.

**Kinetic words:**
- 112 px Sora on a white frosted-glass plate with a soft shadow.
- Placed at a y that never covers markers or the swap card.

## 4. Type
- **Fonts:**
  - Display: Sora 800 (brand, stage words, big numbers).
  - UI: Inter 600/700.
  - Numbers, times and signatures: JetBrains Mono 700/800.
- **Sizes:**
  - Minimum 28 px everywhere, signatures included.
  - Labels 30–36 px.
  - Key values 40–64 px.
  - The hero number auto-fits, up to 150 px.

## 5. 3D and motion
- **Extruded 3D text:** 10–14 depth layers in a darker shade, a gradient face and a light top edge.
- **3D slabs:** panels and candles get a darker side face offset down and right, plus a glossy top highlight.
- **Perspective radar:** ellipse plane (rx 380, ry 176) with rings, a beam and a 160 px target light pillar.
- **Profit card** (`CW=860`, height 960, `CARD_Y=880`):
  - Rendered off-screen and drawn in 64 vertical strips for the rotateY flip.
  - After landing, it tilts by `.14·sin(...)`.
  - Two diagonal light sweeps cross it, at `T.card+1.45` and `T.card+2.05`.
  - A shadow quad under the card follows the tilt.
- **Camera:** one transform per frame for the main stage, built from eased keyframes (focus point and zoom).
- **Shake:** a decaying sine, on the BUY and on the drop.
- **Chart time-axis step:**
  - span ≤ 1500 s → 5 min
  - span ≤ 3600 s → 15 min
  - longer → 30 min

## 6. Look
- **Background:** white, with a faint violet gradient and a grid.
- **Colours:**
  - brand: violet `#6d28d9`
  - buys and profit: green `#10b981`
  - sells: red `#f43f5e`
  - initials out: amber `#f59e0b`
  - profit card: deep violet with neon green `#14f195`
- **Formats:** times in UTC, numbers in en-US format.
- **Leave out:** no source footer and no QR code. "Not financial advice" stays small on the card.

## 7. Audio
- **Bed:** a 130 BPM house/trap remix (kick, clap, hats, sub bass, chord stabs, arp) with SFX on the same grid.
- **Vocal chops:** formant synthesis.
  - `voice()`: a sawtooth glottal source with vibrato and breath noise, filtered through vowel formants (a/o/e/i), with optional vowel morph and pitch glide.
  - `hey()`: a breath attack plus a 3-voice stacked "e→i" shout. A big one lands one beat before `T_TAKE`; a chant plays on beats 1 and 3 of bars 7–8.
  - `chop()`: an offbeat "ah/oh" riff on 16th steps 2, 6, 10 and 14 in bars 3, 4, 7, 8 and 9.
- **Master:**
  1. Scale so that the 99.5th percentile of |x| is 1.1.
  2. Apply `tanh`.
  3. Normalize the peak to −1 dBFS.
  4. Add the overflow past `DUR` onto the start.

  Target mean level ≈ −12 dB.

## 8. PnL card (pnl.html → PNG, 1080×1350)
- **Style:** a neon dark card with a chamfered frame, the Rubik cube logo, "RUBIK AI" in chrome/cyan italic Exo 2, and the badges "AI MEME HUNTER" and "AUTO TRADING 24/7". The art is original: never copy another brand's layout pixel for pixel.
- **Token row:** Solana mark, circular token logo (`?logo=`), `<SYMBOL> / SOL · Solana Meme Coin`, and `Wallet (Solscan) 42ZrQB…knWdz7`.
- **Figures** (from data.js; they must match the video):
  - TOTAL BUY: SOL spent on buys
  - TOTAL SELL: SOL received
  - PNL: SELL − BUY
  - ROI: PNL / BUY
- **Footer:** "Verified on-chain · Solana · <date> · Not financial advice".
- **Check:** nothing touches the frame or the chamfers, and `render_pnl.mjs` prints `window.PNL`.

**Telegram caption** for the PnL photo (owner's chat only, English, HTML). Same formula as Nexora: exactly these two lines, both linked to `https://t.me/keomemex10000`; the raw URL is not shown. This link is for the Telegram caption only, never for TikTok or Instagram:
```html
<tg-emoji emoji-id="5445284980978621387">🚀</tg-emoji> <a href="https://t.me/keomemex10000">RUBIK AI hunts Solana memes: <buy> SOL in → +<pnl> SOL profit taken</a>

<tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> <a href="https://t.me/keomemex10000">DM to buy the BOT</a> <tg-emoji emoji-id="5471978009449731768">👉</tg-emoji>
```
`<buy>`/`<pnl>` rounded to 2 decimals, same as the card.

## 9. Render and QA
```
node render.mjs --stills 0,2.9,4.6,5.8,7.6,13.3,16,18.4
python3 audio.py build/music.wav
node render.mjs --fps 60 --out build/video_silent.mp4
ffmpeg -i build/video_silent.mp4 -i build/music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart out.mp4
node render_pnl.mjs --logo assets/token_<x>.png --symbol <X> --out pnl.png
```
- **Never use `-shortest`.** The frames are `0 … round(DUR×fps) − 1`, which is 1108 frames at 60 fps.
- **Loop check:** diff the stills at `0` and at `DURATION`. The maximum pixel difference must be 0.

**Before publishing, check that:**
- the PnL equals TOTAL SELL − TOTAL BUY from `trades.mjs`, and the trades in `data.js` are exactly its `trades`;
- the signatures match `data.js`;
- the drop lands on the first sell frame;
- the first and last frames match;
- no text is smaller than 28 px;
- key information is inside `SAFE`;
- the plates never cover the BUY marker, the swap card or the sells;
- the feed stays fully visible during every zoom.

## 10. Publish
1. **Store the media:** commit the MP4 and PNG to `rosanguyenactor-sudo/Nexora` on branch `claude/rubik-media-skill` as `rubik/videos/<date>-<ticker>-<pnl>sol.mp4` and `rubik/pnl/<date>-<ticker>.png`, push, and use `https://raw.githubusercontent.com/rosanguyenactor-sudo/Nexora/<sha>/<path>` (check HTTP 200).
2. **Caption (Vietnamese, no links):** write it from the template below, check it with `python3 telegram/rubik_worker.py check-caption --caption-file caption.txt`.
3. **Post:** `python3 telegram/rubik_worker.py publish --video-url <raw mp4> --caption-file caption.txt --id <date-ticker-pnlsol>`. It POSTs to the Make webhook "RUBIK | Webhook → Metricool", which publishes at once (public) to TikTok `solanatradingx100` and Instagram Reels `huntersol9999` (Metricool brand huntersol9999). Run it **once**; if it fails, check Metricool before retrying so nothing is posted twice.
4. **PnL + caption to Telegram:** `report-photo` (owner chat of @GrokAI999_bot only). Never post to a channel.

**Caption template** (example `assets/social_caption_example.txt`):
```
Rubik AI giao dịch meme coin Solana: vào <buy> SOL → chốt lời +<pnl> SOL với $<TICKER> 📈
Bot AI quét token trending, lọc 6 tiêu chí, mua và chốt lời tự động. MC lúc mua ~$<buy MC> → lúc bán ~$<sell MC> · giữ lệnh <hold> · 100% giao dịch on-chain, kiểm chứng được trên Solscan.

Không phải lời khuyên đầu tư. Kết quả quá khứ không đảm bảo kết quả tương lai. Crypto rủi ro cao.

#solana #memecoin #crypto #aitrading #rubikai
```
- Numbers in Vietnamese format (comma decimals) in the caption; the video and PnL stay en-US.
- **No links, no @handles, no "inbox/IB/mua bot"**, no get-rich-quick wording ("làm giàu", "kiếm tiền dễ", "thu nhập thụ động", "cam kết lãi", "không rủi ro", "x100", "pump", "kèo", "airdrop"...). Keep the disclaimer. Exactly 5 hashtags. `rubik_worker.py` enforces this.

## 11. Telegram /wallet job (automation)
| Piece | Where |
|---|---|
| Bot | @GrokAI999_bot ("RubikAi"), Make Telegram connection **12951375** |
| Job queue | Make data store **232982** "RUBIK — /wallet jobs" (record `owner` + `job_<YYYYMMDD-HHmmss>` records, `queued → processing → done/error`) |
| Intake | Make scenario **7531360** "RUBIK \| Telegram @GrokAI999_bot → /wallet (nhận việc)" on custom webhook **3208184**; the bot's Telegram webhook points there (set by on-demand scenario **7531365**, setWebhook, allowed_updates message) |
| Worker API | Make scenario **7531331** "RUBIK \| Worker API" on webhook **3208177**: `claim`, `update`, `report_text`, `report_photo` (owner chat only). Wrong token → 403 |
| Publish | Make scenario "RUBIK \| Webhook → Metricool" (TikTok + Instagram, publish now) |
| Worker | Claude scheduled task "Rubik /wallet worker", hourly, cloud environment "Nexora", repo `rosanguyenactor-sudo/Nexora` attached. Steps: `telegram/WORKER.md` |

Commands: `/wallet <link> <wallet>` in one message, or `/wallet` then the link + wallet in the next message; `/status`, `/help`. The first chat that sends `/start` becomes the owner.
