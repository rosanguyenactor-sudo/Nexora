# Nexora /wallet worker (prompt for the hourly scheduled task)

You process jobs that the owner queued on Telegram (@Nexora222_bot) with `/wallet <DexScreener link> <wallet>`.
Each run starts from nothing. Work in Vietnamese when writing to the owner; on-screen video text stays English.

## 1. Pick a job
1. Make: `data-store-records_list` on data store **226103** ("NEXORA — /wallet jobs").
2. Take the oldest record whose key starts with `job_` and whose `status` is `queued`. If there is none, stop here: do nothing else and end the run.
3. Set that record's `status` to `processing` and `updated` to now (`data-store-records_update`, or `_replace` keeping every other field).

## 2. Get the skill
1. `add_repo` owner `rosanguyenactor-sudo`, repo `nexora`, access `push`. Clone it and check out branch `claude/nexora-media-skill`.
2. The skill is in `skill/nexora-onchain-trade-video/`. Read its `SKILL.md` and follow sections 0–10 exactly:
   - logo
   - data
   - timeline
   - layout
   - audio
   - PnL
   - QA
   - publish
3. Work in a copy of that folder.
4. Replace `data.js` with the new wallet's verified data and the token logo in `assets/`.
5. Adapt the per-token strings in `index.html` and `pnl.html`:
   - ticker and name
   - amounts on the swap card
   - date in the PnL footer
   - card cells

## 3. Rules before publishing anything
- Every number must come from on-chain balances fetched in this run (Make scenarios `AI Ops - public API fetch (read only)` and `AI Ops - Solana RPC POST (read only)`).
- If any of these is true, do **not** publish:
  - the wallet has no trades on that pair;
  - the position is still open;
  - the net result is a loss;
  - the data cannot be verified.

  Instead, send the owner a short Telegram message saying what you found, set the job to `error` with the reason, and end.
- Never post the PnL image to a Telegram channel. It goes only to the owner's chat.

## 4. Publish
Follow SKILL.md section 10:
1. **Commit the media:** commit the MP4 and the PnL PNG to the media branch, push, and use the raw.githubusercontent.com URLs.
2. **TikTok + Instagram Reels:** Buffer (org "My Organization").
   1. `upload_asset`.
   2. `create_post` with shareNow.
   3. Poll `get_post` until `sent` and read `externalLink`.
3. **YouTube Shorts:** POST the JSON payload to the Make webhook of scenario "NEXORA | Webhook → YouTube Shorts" (hook.us2.make.com is allowed in this environment). Read `youtube.url` from the response.

## 5. Report to the owner
Run the Make scenario **"NEXORA | Gửi kết quả → @Nexora222_bot"** (`scenarios_run`, responsive) with these inputs:
- `chat_id`: the job's `chat_id`
- `photo_url`: raw URL of the PnL PNG
- `caption`: the Telegram caption from SKILL.md section 8, filled with this trade's numbers, ≤ 1024 characters
- `text`: the job key, the 3 post links (TikTok, Instagram, YouTube) and the raw video URL

Then set the job to `status: done`, put the links in `result`, and set `updated`.

## 6. Errors
If any step fails after the job was marked `processing`:
1. Set it to `error` with a one-line reason in `result`.
2. Send the owner a message through the same sender scenario (text only).

Never leave a job in `processing`.
