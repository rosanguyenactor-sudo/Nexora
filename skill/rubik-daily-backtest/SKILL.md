---
name: rubik-daily-backtest
description: Daily Rubik AI video (1080x1920, English on-screen text): a 24 h backtest of one fixed rule set on 6 trending Solana meme coins with real GeckoTerminal prices, posted at 08:00 and 20:00 Vietnam time to the TikTok and Instagram connected in Metricool.
---
# Rubik AI daily backtest video

It is a simulation and says so in the video, the caption and the TikTok title. Never remove "BACKTEST", the disclosure box, the disclaimer or the "ran N tests, M lost" line. Never edit a number by hand and never tune `RULES` to make a window pass.

## Build (inside this folder)
1. `python3 backtest.py --history ../../rubik/daily/history.json` (about 3 min). Exit 2: no unused window ended in profit, so post nothing and tell the owner.
2. `node render.mjs --stills 0,2.2,<middle of a winning trade>,<middle of a losing trade>,<last second>` (stills in `build/`). `summary` prints the times. Look at them: logos, text inside x 60–944 and y 210–1530, no overlap. An offensive or sexual ticker or logo: stop, post nothing.
3. `node render.mjs --fps 30 --out build/silent.mp4 && python3 audio.py`
4. `ffmpeg -y -v error -i build/silent.mp4 -i build/music.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 192k -movflags +faststart build/out.mp4` (never `-shortest`)
5. `python3 ../rubik-onchain-trade-video/telegram/rubik_worker.py check-caption --caption-file build/caption.txt` must print "caption ok".

## Publish
1. Copy `build/out.mp4` to `rubik/daily/<YYYYMMDD>_<0800|2000>.mp4`. Append `build/result.json`, with `slot` set to `<YYYYMMDD>_<0800|2000>`, to the list in `rubik/daily/history.json`. Commit both, push to `claude/rubik-media-skill` (`git pull --rebase` on rejection). Raw URL at the pushed sha must answer 200.
2. Metricool brand 7893333, `createScheduledPost` once: slot time, timezone Asia/Ho_Chi_Minh, providers tiktok + instagram, text = caption.txt, media = [raw URL], autoPublish true, instagramData {type REEL, showReelOnFeed true, isAiGenerated true}, tiktokData {title = title.txt, privacyOption PUBLIC_TO_EVERYONE, isAigc true}.
3. One post per slot: check `getScheduledPosts` for the slot before building and again before posting.
