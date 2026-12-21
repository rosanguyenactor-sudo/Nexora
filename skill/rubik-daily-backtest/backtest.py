#!/usr/bin/env python3
"""Fetch real 5m candles of trending Solana tokens and run ONE fixed rule set over 24 hours.

  python3 backtest.py --history ../../rubik/daily/history.json

Writes build/data.js, build/result.json, build/caption.txt, build/title.txt.
Exit 2: no profitable, unused window. Then nothing is published.

Selection (disclosed in the video and the caption): windows from newest to oldest, token groups from
highest trending rank down; the FIRST one that ends above MIN_GAIN is used. Every trade is shown, losses too.
Never tune RULES to make a window pass.
"""
import argparse, base64, io, json, os, re, subprocess, sys, time
from datetime import datetime, timezone, timedelta

RULES = dict(vol_mult=4, rsi_lo=55, rsi_hi=80, stop=.12, trail_from=.20, trail=.25, time_limit=30, size=.35, cost=.01, max_trades=12)
START, MIN_GAIN, STEP = 5.0, 1.03, 300
HERE = os.path.dirname(os.path.abspath(__file__)); B = os.path.join(HERE, 'build')
GT = 'https://api.geckoterminal.com/api/v2/networks/solana'
WSOL = 'So11111111111111111111111111111111111111112'


def get(url, raw=False):
    for i in range(7):
        r = subprocess.run(['curl', '-sL', '-m', '40', '-w', '\n%{http_code}', url], capture_output=True)
        body, _, code = r.stdout.rpartition(b'\n')
        if code == b'200':
            return body if raw else json.loads(body)
        if code == b'404': return None
        time.sleep(12 * (i + 1) if code == b'429' else 4)
    raise SystemExit(f'cannot fetch {url.split("?")[0]} (HTTP {code.decode()})')


def candidates():
    out, seen = [], set()
    for page in (1, 2):
        for p in get(f'{GT}/trending_pools?duration=24h&page={page}')['data']:
            a, rel = p['attributes'], p['relationships']
            base, quote = (rel[k]['data']['id'].split('_', 1)[1] for k in ('base_token', 'quote_token'))
            sym = a['name'].split(' / ')[0].strip()
            if quote != WSOL or base in seen or not re.fullmatch(r'[A-Za-z0-9]{2,10}', sym): continue
            if float(a['reserve_in_usd'] or 0) < 25000 or float(a['volume_usd']['h24'] or 0) < 200000: continue
            seen.add(base); out.append(dict(symbol=sym, mint=base, pool=a['address']))
        time.sleep(4)
    return out[:14]


def candles(pool):
    d = get(f'{GT}/pools/{pool}/ohlcv/minute?aggregate=5&limit=1000&currency=token')
    raw = {int(r[0]): [float(x) for x in r[1:6]] for r in d['data']['attributes']['ohlcv_list']}
    if len(raw) < 60: return []
    out, t, last = [], min(raw), None
    while t <= max(raw):   # no trade in a slot: flat candle at the last close
        out.append([t, *raw[t]] if t in raw else [t, last, last, last, last, 0.]); last = out[-1][4]; t += STEP
    return out


def rsi(cl, n=14):
    d = [b - a for a, b in zip(cl[-n - 1:], cl[-n:])]
    up, dn = sum(x for x in d if x > 0), -sum(x for x in d if x < 0)
    return 100. if dn == 0 else 100 - 100 / (1 + up / dn)


def run(tokens, t0, t1):
    """One position at a time. A signal on a closed candle buys at the next open. A stop inside a candle fills at
    the stop price, or at the open if it gapped below. Stops are checked with the peak known BEFORE the candle."""
    R, bal, trades, pos = RULES, START, [], None
    idx = {k['symbol']: {c[0]: i for i, c in enumerate(k['candles'])} for k in tokens}
    t = t0
    while t < t1:
        if pos:
            c = pos['c'][idx[pos['s']][t]] if t in idx[pos['s']] else None
            if c:
                stop = pos['entry'] * (1 - R['stop']); why = f"stop loss {R['stop']*100:.0f}%"
                if pos['peak'] >= pos['entry'] * (1 + R['trail_from']):
                    tr = pos['peak'] * (1 - R['trail'])
                    if tr > stop: stop, why = tr, 'trailing stop'
                px = None
                if c[3] <= stop: px = min(c[1], stop)
                elif (t - pos['t']) / STEP >= R['time_limit'] - 1 or t + STEP >= t1: px, why = c[4], 'time limit' if t + STEP < t1 else 'end of 24h'
                pos['peak'] = max(pos['peak'], c[2])
                if px:
                    out = pos['sol'] * (1 - R['cost']) * px / pos['entry'] * (1 - R['cost'])
                    bal += out
                    trades.append(dict(symbol=pos['s'], buyTime=pos['t'], sellTime=t + STEP, entry=pos['entry'], exit=px, solIn=pos['sol'], solOut=out, pnl=out - pos['sol'], balance=bal, why=why, volx=pos['volx'], rsi=pos['rsi']))
                    pos = None
        elif len(trades) < R['max_trades']:
            for k in tokens:
                i = idx[k['symbol']].get(t)
                if i is None or i < 20: continue
                cs = k['candles']; p = cs[i - 1]; avg = sum(c[5] for c in cs[i - 13:i - 1]) / 12
                r = rsi([c[4] for c in cs[:i]])
                if avg > 0 and p[4] > p[1] and p[5] >= R['vol_mult'] * avg and R['rsi_lo'] <= r <= R['rsi_hi']:
                    sol = bal * R['size']; bal -= sol; c = cs[i]
                    pos = dict(s=k['symbol'], t=t, entry=c[1], peak=c[1], sol=sol, c=cs, volx=p[5] / avg, rsi=r)
                    break
            if pos: continue     # the entry candle itself can hit the stop
        t += STEP
    return bal, trades


def logo(mint, pool):
    d = get(f'https://api.dexscreener.com/latest/dex/pairs/solana/{pool}') or {}
    url = ((d.get('pairs') or [{}])[0].get('info') or {}).get('imageUrl')
    if not url: return None
    from PIL import Image, ImageChops
    try: im = Image.open(io.BytesIO(get(url.replace('format=auto', 'format=png'), raw=True))).convert('RGBA')
    except (Exception, SystemExit): return None
    s = min(im.size); im = im.crop(((im.width - s) // 2, (im.height - s) // 2, (im.width + s) // 2, (im.height + s) // 2)).resize((300, 300))
    bg = Image.new('RGBA', im.size, '#ffffff'); bg.alpha_composite(im); bg = bg.convert('RGB'); b = io.BytesIO()
    c = bg.getpixel((2, 2)); box = ImageChops.difference(bg, Image.new('RGB', bg.size, c)).convert('L').point(lambda v: 255 if v > 40 else 0).getbbox()
    if box and all(max(abs(p - q) for p, q in zip(bg.getpixel(e), c)) < 40 for e in ((297, 2), (2, 297), (297, 297))):   # plain border: crop to the artwork
        w, h = box[2] - box[0], box[3] - box[1]; m = int(max(w, h) * 1.25)
        if m < 300: n = Image.new('RGB', (m, m), c); n.paste(bg.crop(box), ((m - w) // 2, (m - h) // 2)); bg = n.resize((300, 300))
    bg.save(b, 'PNG')
    return 'data:image/png;base64,' + base64.b64encode(b.getvalue()).decode()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--history', required=True); ap.add_argument('--cache', action='store_true'); a = ap.parse_args()
    os.makedirs(B, exist_ok=True); cache = os.path.join(B, 'market.json')
    hist = json.load(open(a.history)) if os.path.exists(a.history) else []
    if a.cache and os.path.exists(cache): toks = json.load(open(cache))
    else:
        toks = []
        for k in candidates():
            k['candles'] = candles(k['pool']); time.sleep(6)
            if k['candles'] and k['symbol'] not in [x['symbol'] for x in toks]: toks.append(k)
        json.dump(toks, open(cache, 'w'))
    print('tokens', [(k['symbol'], len(k['candles'])) for k in toks])
    end = max(k['candles'][-1][0] for k in toks) // 3600 * 3600
    tried, pick = [], None
    for w in range(0, 5):
        t1 = end - w * 12 * 3600; t0 = t1 - 86400
        for g in range(0, max(1, len(toks) - 5), 2):
            group = toks[g:g + 6]
            if len(group) < 6: continue
            bal, tr = run(group, t0, t1); names = sorted(k['symbol'] for k in group)
            used = any((abs(h['windowEnd'] - t1) < 11 * 3600 and len(set(h['tokens']) & set(names)) >= 3) or h['trades'] == [[x['symbol'], x['buyTime']] for x in tr] for h in hist)
            tried.append(dict(windowEnd=t1, group=g, balance=round(bal, 3), trades=len(tr), used=used))
            if not pick and not used and bal >= START * MIN_GAIN and len(tr) >= 4: pick = (bal, tr, group, t0, t1)
    for x in tried: print(x)
    if not pick: print('NO PROFITABLE UNUSED WINDOW'); sys.exit(2)
    bal, tr, group, t0, t1 = pick
    check = START
    for x in tr: check += x['pnl']; assert abs(check - x['balance']) < 1e-9
    assert abs(check - bal) < 1e-9
    toksOut = []
    for k in group:
        toksOut.append(dict(symbol=k['symbol'], mint=k['mint'], logo=logo(k['mint'], k['pool']))); time.sleep(.5)
    by = {k['symbol']: k['candles'] for k in group}
    for x in tr: x['candles'] = [c[:5] for c in by[x['symbol']] if x['buyTime'] - 14 * STEP <= c[0] < x['sellTime']]
    lost = sum(x['balance'] < START for x in tried)
    wins = sum(x['pnl'] > 0 for x in tr); res = dict(start=START, final=bal, wins=wins, losses=len(tr) - wins, windowStart=t0, windowEnd=t1, tokens=toksOut, trades=tr, tried=len(tried), lost=lost)
    open(os.path.join(B, 'data.js'), 'w').write('window.DATA = ' + json.dumps(res) + ';\n')
    json.dump(dict(slot=None, windowStart=t0, windowEnd=t1, final=round(bal, 4), wins=wins, losses=len(tr) - wins, tried=len(tried), lost=lost, tokens=[k['symbol'] for k in group], trades=[[x['symbol'], x['buyTime']] for x in tr]), open(os.path.join(B, 'result.json'), 'w'), indent=1)
    vn = lambda v: f'{v:.2f}'.replace('.', ',')
    vt = lambda s: datetime.fromtimestamp(s, timezone(timedelta(hours=7))).strftime('%H:%M %d/%m')
    best = max(tr, key=lambda x: x['pnl'])
    cap = f"""Bot AI giao dịch meme coin Solana: 5 SOL thành {vn(bal)} SOL trong backtest 24 giờ 📊

Rubik AI theo dõi 6 token đang thịnh hành, mỗi token là một mặt của khối Rubik. {len(tr)} lệnh thử nghiệm: {wins} thắng, {len(tr) - wins} thua. Lệnh tốt nhất: ${best['symbol']} {'+' if best['pnl'] >= 0 else '-'}{vn(abs(best['pnl']))} SOL. Dữ liệu từ {vt(t0)} đến {vt(t1)}.

Bạn sẽ bỏ qua lệnh nào? Bình luận cho mình biết nhé 👇

⚠️ Đây là BACKTEST, không dùng tiền thật. Giá thật từ GeckoTerminal, lệnh là mô phỏng. Mình đã chạy {len(tried)} bài thử, {lost} bài bị lỗ, và chọn đăng một bài có lãi, nên giao dịch thật sẽ khác. Không phải lời khuyên đầu tư. Crypto rủi ro cao, có thể mất toàn bộ vốn.

#solana #memecoin #crypto #backtest #rubikai
"""
    open(os.path.join(B, 'caption.txt'), 'w').write(cap)
    open(os.path.join(B, 'title.txt'), 'w').write(f'Bot AI giao dịch meme coin Solana: 5 thành {vn(bal)} SOL (backtest)')
    print('PICK', {k: res[k] for k in ('final', 'wins', 'losses')}); print(cap)


main()
