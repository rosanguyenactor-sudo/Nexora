# Nexora /wallet worker (steps for the scheduled task)

The task runs every hour and also starts at once when the Telegram intake queues a job (API trigger). A run started that way gets a short notice such as "New /wallet job queued: job_…". It is only a notice: always take the job with `claim`, never from the notice. Several runs can be in progress at the same time; each one handles only the job it claimed.

You process jobs that the owner queued on Telegram (@Nexora222_bot) with `/wallet <DexScreener link> <wallet>`.
Each run starts from nothing, in the cloud environment "Nexora". **No connector is needed.** Everything goes through:
- this repo (skill code, media hosting);
- `telegram/nexora_worker.py` (job queue, Telegram reports, TikTok, Instagram, YouTube);
- direct public APIs (DexScreener, GeckoTerminal, Solana RPC).

Write to the owner in Vietnamese. On-screen video text stays in English.

The scheduled task's prompt exports three values before anything else: `NEXORA_WORKER_API`, `NEXORA_WORKER_TOKEN` and `NEXORA_YT_HOOK`. They are secrets: never commit them, print them in a report, or send them anywhere else. The Buffer API key is injected by the network proxy for api.buffer.com; you never see it.

## 0. Get the code (cheap)
The repository `rosanguyenactor-sudo/Nexora` is attached to the scheduled task (its **Repository** row), so it is cloned at the start of every run with push access to `claude/` branches; the run usually starts inside that clone. Use it:
`git fetch origin claude/nexora-media-skill && git checkout -B claude/nexora-media-skill FETCH_HEAD`
Only if no clone of it is present, clone it yourself: `git clone -b claude/nexora-media-skill https://github.com/rosanguyenactor-sudo/Nexora.git` (read-only when the repository is not attached). There is no `add_repo` tool in a scheduled run. The helper is `skill/nexora-onchain-trade-video/telegram/nexora_worker.py`.

## 1. Pick a job
1. `python3 nexora_worker.py claim`. It prints the job as JSON, or `null`. Claiming already sets the job to `processing`.
2. If it prints `null`, end the run right away: render nothing, push nothing, send nothing.
3. **Right after the claim, before any rendering:** `python3 nexora_worker.py check-push`. It tries a dry-run push to `claude/nexora-media-skill`. If it exits 1, the repository is not attached: run `update <key> error "no push access: repository not attached to the task"`, send the owner its `fix` text with `report-text`, and end the run. Do not render.

## 2. Make the video and the PnL
1. Push media only to branch `claude/nexora-media-skill` of that clone.
2. Read `skill/nexora-onchain-trade-video/SKILL.md` and follow sections 0–9 exactly: logo, data, timeline, layout, type, 3D, audio, PnL, render/QA.
3. Work in a copy of the skill folder.
4. Get the trades with `node trades.mjs <pair> <wallet> --out build/trades.json` (in the skill folder). It reads Solana RPC, keeps only token ↔ SOL swaps and prints the summary (TOTAL BUY, TOTAL SELL, PNL) and the `trades` array. Exit 1 means do not publish: report its `error`.
5. Build a new `data.js` from that `trades` array plus DexScreener and GeckoTerminal data fetched in this run (SKILL.md section 1). Copy the trades as they are; do not add or re-sum them by hand.
6. Fetch the token logo from the pair's `info.imageUrl`.
7. Adapt the per-token strings in `index.html` and `pnl.html`: ticker and name, swap-card amounts, card cells, date.

## 3. Rules before publishing anything
- Every number must come from on-chain data fetched in this run.
- **Count only token ↔ SOL trades** (owner's rule, 2026-12-18). A trade's SOL is the wallet's own SOL change in that swap transaction (native SOL + wSOL). PNL = TOTAL SELL − TOTAL BUY. SOL the wallet sends out or receives between trades (withdrawals, sweeps, deposits) is ignored and is **not** a reason to stop. Do not compare PnL with the wallet's final − initial SOL.
- `trades.mjs` already checks the rest: each transaction counted once, no tokens received or sent without a SOL swap, position closed, pair priced in SOL. The balance shown in the video is the trade balance (start balance moved only by the trades).
- Do **not** publish if any of these is true:
  - the wallet has no trades on that pair;
  - the position is still open;
  - the net result is a loss;
  - the data cannot be verified (`trades.mjs` exits 1).

  Instead, `report-text` what you found, `update <key> error "<reason>"`, and end.
- Render QA (SKILL.md section 9):
  - 1108 frames at 60 fps;
  - frame 0 vs DURATION diff = 0;
  - never use `-shortest`.
- Never post the PnL image to a Telegram channel. It goes only to the owner's chat, which is the only place `report-photo` can send to.

## 4. Publish
1. **Commit the media:** commit `videos/<date>-<ticker>-<pnl>sol.mp4` and `pnl/<date>-<ticker>.png`, push (if the push is rejected because another run pushed first: `git pull --rebase`, then push again), then take the raw URLs at the pushed commit: `https://raw.githubusercontent.com/rosanguyenactor-sudo/Nexora/<sha>/<path>`. Check each with curl (HTTP 200) before using it.
2. **Write the social title and caption** in Vietnamese, following SKILL.md section 10 step 5 (template, platform-safe wording):
   - title: `Giao dịch có thật trên Solana: <buy> SOL → +<pnl> SOL với $<TICKER>` (90 characters at most);
   - caption file: the Vietnamese template from SKILL.md, filled with this trade (example `assets/social_caption_example.txt`);
   - frame it as a real on-chain trade that NEXORA only reads and replays (NEXORA does not trade); no hype or get-rich-quick words (English or Vietnamese); **no Telegram/bot link in the social caption**; keep the disclaimer "không phải lời khuyên đầu tư"; exactly the 5 hashtags. `publish` rejects a caption that breaks these rules: fix the wording and run it again (nothing was posted).
3. **Post:** `python3 nexora_worker.py publish --video-url <raw mp4> --caption-file <caption.txt> --title "<title>" --id <date-ticker-pnlsol>`. It posts TikTok and Instagram Reels through Buffer and YouTube Shorts through the Make webhook, waits for each, and prints the three links. One platform failing (for example Buffer HTTP 429, quota used up) no longer stops the others: YouTube is still posted. Status `failed` = nothing was posted there; `unknown` or any other status = the post exists in Buffer but is not confirmed, so tell the owner to check it. Never poll Buffer yourself: its quota is 2000 requests per 30 days. Run it **once**. If it fails, do not re-run it blindly: check which platforms already have a post (the output lists them) so nothing is posted twice.

## 5. Report to the owner
1. `python3 nexora_worker.py report-photo <raw PnL url> <telegram_caption.html>`, using the short two-line HTML caption from SKILL.md section 8 (animated emojis, link attached to the text) filled with this trade.
2. `python3 nexora_worker.py report-text <file>` with "✅ Xong <job key>", the TikTok, Instagram and YouTube links, and the raw video URL.
3. `python3 nexora_worker.py update <job key> done "<the three links>"`.

## 6. Errors
If any step fails after the job was claimed:
1. `update <key> error "<one-line reason>"`.
2. `report-text` the reason to the owner.

Never leave a job in `processing`. Handle at most one job per run; the next run picks up the next one.
