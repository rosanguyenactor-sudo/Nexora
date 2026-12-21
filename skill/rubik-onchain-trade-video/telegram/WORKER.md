# Rubik /wallet worker (steps for the scheduled task)

The task runs every hour in the cloud environment "Nexora" and handles jobs the owner queued on Telegram (@GrokAI999_bot) with `/wallet <DexScreener link> <wallet>`. The wallet is the Rubik AI bot's own wallet, so the video says "Rubik AI" traded. **No connector is needed.**

Write to the owner in Vietnamese. Video and PnL text in English. Social caption in Vietnamese, no links.

The task prompt exports `RUBIK_WORKER_API`, `RUBIK_WORKER_TOKEN` and `RUBIK_PUBLISH_HOOK`. They are secrets: never commit, print or send them anywhere.

## 0. Code
The repo `rosanguyenactor-sudo/Nexora` is attached to the task. In the clone:
`git fetch origin claude/rubik-media-skill && git checkout -B claude/rubik-media-skill FETCH_HEAD`
Helper: `skill/rubik-onchain-trade-video/telegram/rubik_worker.py` (below: `W`).

## 1. Pick a job
1. `python3 W claim` → job JSON or `null`. On `null`, end the run at once (nothing rendered, pushed or sent).
2. Right after the claim: `python3 W check-push`. Exit 1 → `update <key> error "no push access"`, `report-text` its `fix` text, end.

## 2. Video + PnL
Follow `skill/rubik-onchain-trade-video/SKILL.md` sections 0–9 in a copy of the skill folder:
1. `node trades.mjs <pair> <wallet> --out build/trades.json`. Exit 1 → do not publish: `report-text` the reason in Vietnamese (e.g. lệnh lỗ / vị thế còn mở / không kiểm chứng được), `update <key> error "<reason>"`, end.
2. Build `data.js` from that `trades` array + DexScreener + GeckoTerminal fetched in this run. Copy the trades as they are.
3. Token logo from the pair's `info.imageUrl` (+`&format=png`).
4. Adapt per-token strings in `index.html` and `pnl.html`.
5. Render + QA (1108 frames at 60 fps, frame 0 = DURATION, never `-shortest`).

## 3. Publish
1. Commit `rubik/videos/<date>-<ticker>-<pnl>sol.mp4` and `rubik/pnl/<date>-<ticker>.png`, push to `claude/rubik-media-skill` (`git pull --rebase` on rejection), take raw URLs at the pushed sha, check HTTP 200.
2. Caption from SKILL.md section 10 (Vietnamese, no links, disclaimer, 5 hashtags); `python3 W check-caption --caption-file caption.txt`.
3. `python3 W publish --video-url <raw mp4> --caption-file caption.txt --id <date-ticker-pnlsol>` **once** (TikTok + Instagram via Metricool, public, now).

## 4. Report
1. `python3 W report-photo <raw PnL url> tg_caption.html` (SKILL.md section 8 caption).
2. `python3 W report-text <file>`: "✅ Xong <job key> — đã đăng TikTok + Instagram", the caption, the raw video URL.
3. `python3 W update <key> done "<summary>"`.

## 5. Errors
Any failure after the claim: `update <key> error "<reason>"` and `report-text` the reason. Never leave a job in `processing`. At most one job per run.
