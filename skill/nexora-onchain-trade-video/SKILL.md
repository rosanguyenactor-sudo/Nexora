---
name: nexora-onchain-trade-video
description: Turn a Solana wallet address and a DexScreener pair link into (1) a short, seamlessly looping vertical video (1080x1920, 60 fps, ~18.5 s) branded "Nexora AI" that shows the wallet's real trades (scan, filter, buy, hold, take profit) with 3D motion graphics, camera moves, platform-safe layout and a 130 BPM remix with vocal chops, and (2) a NEXORA AI PnL card (1080x1350) with the token logo plus a short Telegram caption. Every number comes from on-chain balances. Use when asked to make a promo video, PnL image or post for a wallet's meme-coin trade, including the Telegram command /wallet <dexscreener link> <wallet>.
---

# Nexora AI: on-chain trade video + PnL card (v3.1)

One wallet, one token. The outputs are:
- a looping MP4 for TikTok, Instagram Reels and YouTube Shorts;
- a PnL PNG plus a Telegram caption, which the user posts to their channel themselves.

Every figure comes from a transaction the viewer can look up. Nothing is simulated, and no outcome is claimed beyond what the chain shows.

## Inputs
- **Required:** wallet address and DexScreener pair link. These come from chat or from the Telegram command `/wallet <link> <wallet>`.
- **Optional:**
  - brand (default `Nexora AI`)
  - music file (default: the synthesized 130 BPM remix)
  - DM link for the caption (default `t.me/mrpumpsolana`)

## Files
| File | Part |
|---|---|
| `data.js` | Verified data: trades, pool, mint, candles, SOL price |
| `index.html` | Video canvas renderer. `render(t)` draws second `t`, and `render(0)` equals `render(DURATION)` |
| `render.mjs` | Playwright → JPEG frames → ffmpeg H.264. Flags: `--stills a,b,c` for previews, `--fps`, `--out` |
| `audio.py` | Remix bed, vocal chops and SFX on one grid. The tail is wrapped onto the start so the loop is seamless |
| `pnl.html` | PnL card renderer. Takes `?logo=<file>&symbol=<TICKER>` and exposes `window.PNL` |
| `render_pnl.mjs` | `node render_pnl.mjs --logo assets/token_x.png --symbol X --out pnl.png` |
| `assets/nexora_logo.js` | Nexora AI brand mark as a PNG data URL (`window.NEXORA_LOGO`), loaded by `index.html` and `pnl.html` |
| `assets/token_<ticker>.png` | Token logo (800×800 PNG) |
| `brand/` | Logo kit: `make_logo.py` (SVG, text as paths) + `render_logo.mjs` (PNG); icon, avatar, horizontal and stacked lockups |

## 0. Brand logo (always)
Every video and PnL card carries the Nexora AI mark: a squircle with a violet → night-blue gradient and an **N drawn as a price line** (up, dip, rally) ending in a neon-green arrow, with two violet data-point nodes.
- **Video header:** 86 px at `(SAFE.x0, 214)`, with a soft drop shadow, next to the 3D "Nexora AI" wordmark.
- **Video profit card:** 72 px at the top left, next to `$TICKER · Name`.
- **PnL card:** 230 px at the top left with a violet glow, next to "NEXORA AI".
- **How it is loaded:** `assets/nexora_logo.js` holds the mark as a data URL so the canvas stays untainted under `file://`. `LOGO.decode()` is awaited before `READY`.
- **If the brand mark changes:** edit `brand/make_logo.py`, run `python3 make_logo.py && node render_logo.mjs`, then regenerate `assets/nexora_logo.js` from `nexora_icon.svg` at 512 px.
- **Colours:** violet `#5b21b6 → #2a0b6b → #0b1633`, neon green `#14f195`, nodes `#8b5cf6`. Wordmark: Sora 800, "NEXORA" white or ink `#140b2e`, "AI" green (`#059669` on light backgrounds).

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
- **Style:** a neon dark card with a chamfered frame, the Nexora N logo, "NEXORA AI" in chrome/cyan italic Exo 2, and the badges "AI MEME HUNTER" and "AUTO TRADING 24/7". The art is original: never copy another brand's layout pixel for pixel.
- **Token row:** Solana mark, circular token logo (`?logo=`), `<SYMBOL> / SOL · Solana Meme Coin`, and `Wallet (Solscan) 42ZrQB…knWdz7`.
- **Figures** (from data.js; they must match the video):
  - TOTAL BUY: SOL spent on buys
  - TOTAL SELL: SOL received
  - PNL: SELL − BUY
  - ROI: PNL / BUY
- **Footer:** "Verified on-chain · Solana · <date> · Not financial advice".
- **Check:** nothing touches the frame or the chamfers, and `render_pnl.mjs` prints `window.PNL`.

**Telegram caption** (English, short; the user posts it to their channel themselves). It is HTML (send with `parse_mode: HTML`; `nexora_worker.py` switches it on by itself when the text has tags):
- The link `https://t.me/mrpumpsolana` is attached to the text of both lines; the raw URL is not shown.
- The emojis are Telegram's official animated emojis (set `RestrictedEmoji`, "Animated Emoji"). @Nexora222_bot may send them: Telegram keeps the `custom_emoji` entities, checked on 12 Dec 2026.
- Keep the exact two lines and nothing else. Example: `assets/telegram_caption_example.html`.
```html
<tg-emoji emoji-id="5445284980978621387">🚀</tg-emoji> <a href="https://t.me/mrpumpsolana">NEXORA AI hunts Solana memes: <buy> SOL in → +<pnl> SOL profit taken</a>

<tg-emoji emoji-id="5372981976804366741">🤖</tg-emoji> <a href="https://t.me/mrpumpsolana">DM to buy the BOT</a> <tg-emoji emoji-id="5471978009449731768">👉</tg-emoji>
```
`<buy>` = TOTAL BUY rounded to 2 decimals, `<pnl>` = PNL rounded to 2 decimals (same numbers as the card). Escape `&`, `<`, `>` in any text you add.

**Animated emoji IDs** (same set), for other messages: 🚀 5445284980978621387 · 🤖 5372981976804366741 · 👉 5471978009449731768 · 💎 5471952986970267163 · 🔥 5420315771991497307 · 📈 5373001317042101552 · ✅ 5427009714745517609 · 💰 5375296873982604963. Write each as `<tg-emoji emoji-id="ID">🚀</tg-emoji>`. To look up more, run Make scenario 7421520 "NEXORA | Telegram tra emoji động (read only)" with `method: getStickerSet`, `body: {"name":"RestrictedEmoji"}` and `want: "<emoji>,<emoji>"`.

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
1. **Store the media:** commit the MP4 and the PNG to `rosanguyenactor-sudo/Nexora` as `videos/<date>-<ticker>-<pnl>sol.mp4` and `pnl/<date>-<ticker>.png`, then push the media branch.
   - Use the `raw.githubusercontent.com/...` URL as the public file URL.
   - Cloud sessions cannot create GitHub releases (HTTP 403).
2. **Post with `telegram/nexora_worker.py publish --video-url <raw mp4> --caption-file <txt> --title <title>`.** No connector is needed.
   - **TikTok `nexora.aisol` and Instagram `pumpmeme.crypto`:** the script calls Buffer's GraphQL API at `https://api.buffer.com` (`createPost`, `mode: shareNow`, `needsApproval: false`, video by URL). TikTok gets a title and `isAiGenerated: true`; Instagram is a reel with `shouldShareToFeed: true`.
     - The Buffer API key is a network secret on the environment for `api.buffer.com`; the proxy injects it, so the script sends no Authorization header.
     - The script checks each post every 100 s, at most 3 times (8 requests per video at most; 6 videos a day stay under the Buffer limit of 2000 API requests per 30 days), and prints `externalLink`.
   - **YouTube Shorts:** it POSTs `{id, video_url, title (≤100 chars, ends with #Shorts), caption, hashtags[], visibility:"public", platforms:["youtube"]}` to the Make webhook of scenario `NEXORA | Webhook → YouTube Shorts`. That webhook accepts only `raw.githubusercontent.com/rosanguyenactor-sudo/Nexora/` URLs and returns `{"youtube":{"url":"https://www.youtube.com/shorts/<id>"}}`.
   - `--draft` creates Buffer drafts, checks them, deletes them and skips YouTube: use it to test.
   - In a chat session with the Buffer connector you can post the same way with `upload_asset` + `create_post`. Do not post twice.
3. **Do not rely on the old Make scenario 7415012 (GitHub push → Buffer).** Its GraphQL request misses `needsApproval` and uses a fragment type that does not exist, so it never created a post. It was switched off on 2026-12-24. Two of its channel IDs are not in the organization.
4. **PnL and caption:** send them only to the user's task bot on Telegram, @Nexora222_bot (`nexora_worker.py report-photo` / `report-text`, which can only reach the owner's chat). **Never post to the channel**: the user posts there themselves.
5. **Social caption (TikTok, Instagram, YouTube): Vietnamese, short, platform-safe.** `nexora_worker.py publish` checks it and refuses to post if a rule fails.
   - **Title** (TikTok title; YouTube adds ` #Shorts`), 90 characters at most:
     `Giao dịch có thật trên Solana: <buy> SOL → +<pnl> SOL với $<TICKER>`
   - **Caption** (same text on all three; example `assets/social_caption_example.txt`):
     ```
     Giao dịch có thật trên Solana, đọc lại từ on-chain: <buy> SOL → +<pnl> SOL với $<TICKER>.
     Entry MC ~$<buy MC> → exit MC ~$<sell MC> · giữ <hold> · kiểm chứng trên Solscan.

     NEXORA AI chỉ đọc và phát lại dữ liệu on-chain, không tự giao dịch.

     Chỉ để tìm hiểu, không phải lời khuyên đầu tư. Hiệu suất quá khứ không bảo đảm tương lai. Crypto rủi ro cao.

     #solana #memecoin #onchain #crypto #nexoraai
     ```
   - Use exactly these 5 hashtags (Instagram allows 5; YouTube gets `#Shorts` added).
   - **Platform-safe wording — changed 2026-12-22 after TikTok removed videos and warned the account for repeat violations:**
     - State facts only (SOL amounts, market cap, hold time). Frame it as a real on-chain trade that NEXORA only **reads and replays** — never call NEXORA an "AI trading bot" and never say it "realized PnL" (NEXORA does not trade; the trade is some wallet's own on-chain activity).
     - **No Telegram/bot link in the social caption** (off-platform promotion is a top removal cause). The bot link belongs only in the Telegram caption sent to the owner (section 8).
     - Never write get-rich-quick / scam / spam bait, in English or Vietnamese: "get rich", "x10/x100", "moon", "pump", "guaranteed"/"bao lãi"/"chắc thắng", "risk-free"/"không rủi ro", "signal group"/"nhóm tín hiệu", "DM to buy"/"mua bot". Always keep the disclaimer "không phải lời khuyên đầu tư".
     - `publish` enforces: caption is Vietnamese, has the disclaimer, no `t.me/` link, at most 5 hashtags, 600 characters or less.

## 11. Telegram /wallet job (automation)
| Piece | Where |
|---|---|
| Job queue | Make data store **226103** "NEXORA — /wallet jobs". Record `owner` = owner chat ID + state (`idle` / `awaiting_input`); records `job_<YYYYMMDD-HHmmss>` = jobs (`queued` → `processing` → `done` / `error`) |
| Intake | Make scenario **7417349** "NEXORA \| Telegram @Nexora222_bot → /wallet (nhận việc)" (Telegram connection 12816273, hook 3176984), built by `telegram/build_blueprints.py <conn> <hook>` |
| Worker API | Make scenario **7417526** "NEXORA \| Worker API" on custom webhook **3177052**, built by `telegram/build_worker_api.py <conn> <hook> <token>`. Actions: `ping`, `claim` (oldest `queued` job → `processing`, returned), `update` (processing / done / error), `report_photo`, `report_text` (owner chat only). A wrong token gets HTTP 403. The webhook URL and token live only in the scheduled task's prompt, never in this repo |
| Report back (chat sessions) | Make scenario **7417336** "NEXORA \| Gửi kết quả → @Nexora222_bot" (on-demand inputs: chat_id, photo_url, caption, text) |
| Command menu + buttons | Make scenario **7417324** "đăng ký menu lệnh + nút /wallet" (setMyCommands: /wallet, /status, /help; then sends the owner a persistent reply keyboard: `/wallet` on row 1, `/status` · `/help` on row 2), run once. Every owner reply from the intake re-sends the same keyboard |
| Start at once | When the intake queues a job it POSTs to the worker task's **API trigger** (`https://api.anthropic.com/v1/claude_code/routines/<trigger id>/fire`, headers `anthropic-beta: experimental-cc-routine-2026-04-01`, `anthropic-version: 2023-06-01`), so the worker starts within seconds and the bot answers "🚀 Claude đã bắt đầu…". The token is made at claude.ai/code/routines (task → Edit → Trigger + → API → Generate token, shown once) and lives only in the Make HTTP "API key" connection **12822312** (`Authorization: Bearer <token>`), passed as the third argument of `build_blueprints.py`. Scenario **7422087** "Khởi động worker ngay (on-demand)" fires the task by hand (returns status + session URL). If the fire fails, the hourly run picks the job up |
| Worker | Claude Code scheduled task, hourly plus the API trigger, fresh session in the cloud environment **"Nexora"** (allows api.dexscreener.com, api.geckoterminal.com, api.mainnet-beta.solana.com, cdn/dd.dexscreener.com, hook.us2.make.com; Buffer key saved as a network secret for api.buffer.com). It needs **no connector**: queue and Telegram through the Worker API, posts through `telegram/nexora_worker.py`, code and media through this repo. Steps: `telegram/WORKER.md` |

**Commands:**
- `/wallet <link> <wallet>`: queues a job in one message.
- `/wallet` alone: the bot asks for the link + wallet and takes them from the next message.
- **/wallet button** (under the chat box): same as sending `/wallet` alone. If the buttons are hidden, send `/help` (or tap the ⌨️ icon) to bring them back.

**Ownership:** the first chat that sends `/start` after the bot is connected becomes the owner. Anyone else gets "bot riêng".
