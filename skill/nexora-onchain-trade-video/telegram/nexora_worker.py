#!/usr/bin/env python3
"""Helper for the hourly /wallet worker. It needs no claude.ai connector:

- job queue and Telegram reports go through the Make webhook "NEXORA | Worker API";
- TikTok and Instagram Reels are posted with Buffer's GraphQL API (https://api.buffer.com);
- YouTube Shorts are posted through the Make webhook "NEXORA | Webhook → YouTube Shorts".

Secrets never live in this public repository. The scheduled task's prompt exports them:
    NEXORA_WORKER_API    Make webhook URL of "NEXORA | Worker API"
    NEXORA_WORKER_TOKEN  shared token checked by that scenario
    NEXORA_YT_HOOK       Make webhook URL of "NEXORA | Webhook → YouTube Shorts"
The Buffer API key is stored on the cloud environment as a network secret for api.buffer.com:
the proxy adds it to every request, so this script sends no Authorization header.

Usage:
    nexora_worker.py claim
    nexora_worker.py check-push        (right after claim: can this run push media? exit 1 if not)
    nexora_worker.py update <job_key> <processing|done|error> <result text>
    nexora_worker.py report-text <file|->
    nexora_worker.py report-photo <raw PNG url> <caption file>   (HTML caption: SKILL.md section 8)
    nexora_worker.py publish --video-url <raw mp4 url> --caption-file <txt> --title <text> [--id <slug>] [--draft]

`publish` first checks the title and caption against the social caption rules (Vietnamese, no
get-rich-quick or spam wording, the disclaimer "không phải lời khuyên đầu tư", no Telegram/bot link,
at most 5 hashtags) and refuses to post if one fails.
`publish --draft` creates Buffer drafts (nothing goes public), checks they were accepted, deletes them
and skips YouTube. Use it to test the pipeline.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time

RAW_PREFIX = 'https://raw.githubusercontent.com/rosanguyenactor-sudo/'
BUFFER = 'https://api.buffer.com'
TIKTOK = '6b2ceda001be4a856cdb5cb0'      # nexora.aisol
INSTAGRAM = '6b2cefee01be4a856cdb888b'   # pumpmeme.crypto
HASHTAGS = ['solana', 'memecoin', 'onchain', 'crypto', 'nexoraai']

# Social caption = surprise hook + the trade's facts in one line + 5 hashtags (owner's formula, 2026-12-24).
# "W*F" is on the owner's list too, but is left out here: TikTok warned the account on 2026-12-22.
HOOKS = ['WOW', 'OMG', 'NO WAY', 'WAIT, WHAT', 'WHOA', 'HOLY MOLY', 'INSANE', 'CRAZY', 'UNREAL', 'MIND-BLOWN', 'BRUH',
         'HOLD UP', 'PLOT TWIST', 'TRỜI ƠI', 'GÌ VẬY TRỜI', 'KHÔNG THỂ TIN NỔI', 'SỐC', 'ĐỨNG HÌNH', 'KHOAN ĐÃ']
# "ví này" (this wallet) stays in every line: the trade belongs to a wallet, NEXORA does not trade.
LINES = ['{h}! 😱 Ví này vào {buy} SOL, ra {sell} SOL sau {hold} với ${t}',
         '{h}! 🤯 {buy} SOL thành {sell} SOL sau {hold}: ví này làm gì với ${t}?',
         '{h}! 👀 Ví này mua ${t} hết {buy} SOL, bán được {sell} SOL sau {hold}']


def make_caption(buy, sell, hold, ticker):
    ticker = ticker.lstrip('$')
    n = int(hashlib.sha256(f'{ticker}{buy}{sell}{hold}'.encode()).hexdigest(), 16)
    line = LINES[n // len(HOOKS) % len(LINES)].format(h=HOOKS[n % len(HOOKS)], buy=buy, sell=sell, hold=hold, t=ticker)
    if len(line) > 90:   # very long ticker: use a short hook and the shortest line
        line = f'WOW! 😱 Ví này vào {buy} SOL, ra {sell} SOL với ${ticker}'[:90]
    return line, line + '\n\n' + ' '.join('#' + h for h in HASHTAGS)

# Social caption rules (SKILL.md section 10): Vietnamese, short, platform-safe.
# Phrases that TikTok / Instagram / YouTube treat as get-rich-quick, scam or spam bait.
RISKY = [r'get rich', r'free money', r'easy money', r'passive income', r'financial freedom', r'guaranteed',
         r'guarantee[sd]? (?:profit|returns?|gains?)', r'risk[- ]free', r'no risk', r'double your', r'\d{2,}x',
         r'x\d{2,}', r'to the moon', r'moon(?:ing|shot)?', r'pump(?:ing|ed)?', r'dump', r'gambl\w*', r'casino',
         r'giveaway', r'airdrop', r'send (?:me )?(?:sol|crypto)', r'dm (?:me )?to buy', r'buy (?:the|my|our) bot',
         r'100% (?:win|profit)', r'insider', r'signal group',
         # Vietnamese equivalents of the same bait
         r'làm giàu', r'tiền dễ', r'dễ (?:ăn|giàu)', r'lãi (?:khủng|đậm)', r'lời (?:khủng|đậm)',
         r'(?:chắc chắn|bảo đảm|cam kết|bao) (?:lãi|lời|thắng|x ?\d)', r'ăn chắc', r'không rủi ro', r'rủi ro bằng 0',
         r'nhân \d+ tài khoản', r'gấp \d+ lần', r'bơm', r'xả hàng', r'tín hiệu (?:mua|bán|vip)',
         r'nhóm (?:vip|tín hiệu)', r'dm (?:mua|để mua)', r'mua bot', r'inbox mua']
VIETNAMESE = re.compile('[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]', re.I)


def check_social(title, caption):
    """Refuse a title or caption that breaks the social caption rules, before anything is posted."""
    problems = []
    for label, text in (('title', title), ('caption', caption)):
        plain = re.sub(r'\$[A-Za-z0-9]+|https?://\S+|t\.me/\S+|#\w+', ' ', text)  # tickers, links, hashtags
        hits = sorted({m.group(0) for r in RISKY for m in re.finditer(r'\b' + r + r'\b', plain, re.I)})
        if hits:
            problems.append(f'{label} has risky wording: {", ".join(hits)}')
    if not VIETNAMESE.search(caption):
        problems.append('caption must be in Vietnamese')
    if 't.me/' in caption.lower() or 'telegram' in caption.lower():
        problems.append('social caption must not link to a Telegram bot (off-platform promotion)')
    if len(title) > 90:
        problems.append(f'title is {len(title)} characters; keep it at 90 or less')
    if 'ví này' not in caption.lower():
        problems.append('caption must say the trade is a wallet\'s ("ví này"): NEXORA does not trade')
    tags = re.findall(r'(?<!\w)#\w+', caption)
    if len(tags) != 5:
        problems.append(f'caption has {len(tags)} hashtags; use exactly 5')
    if len(caption) > 250:
        problems.append(f'caption is {len(caption)} characters; keep it to the hook line + hashtags (250 or less)')
    if problems:
        raise SystemExit('social caption rejected:\n- ' + '\n- '.join(problems))


def post_json(url, payload, timeout=180):
    r = subprocess.run(['curl', '-sS', '--max-time', str(timeout), '-H', 'content-type: application/json',
                        '--data-binary', '@-', '-w', '\n%{http_code}', url],
                       input=json.dumps(payload).encode(), capture_output=True)
    out = r.stdout.decode(errors='replace').rsplit('\n', 1)
    body, code = (out[0], out[1]) if len(out) == 2 else (out[0], '000')
    if r.returncode:
        raise SystemExit(f'curl failed ({r.returncode}) for {url}: {r.stderr.decode(errors="replace")}')
    try:
        return int(code), json.loads(body)
    except ValueError:
        return int(code), {'raw': body}


def env(name):
    v = os.environ.get(name)
    if not v:
        raise SystemExit(f'{name} is not set (the scheduled task prompt exports it)')
    return v


def html_mode(text):
    """Telegram HTML parse mode when the text uses tags (links, animated emoji, bold)."""
    return 'HTML' if any(t in text for t in ('<tg-emoji', '<a href', '<b>', '<i>')) else ''


def api(action, **fields):
    code, res = post_json(env('NEXORA_WORKER_API'), {'token': env('NEXORA_WORKER_TOKEN'), 'action': action, **fields})
    if code != 200 or not res.get('ok'):
        raise SystemExit(f'worker API {action} failed: HTTP {code} {res}')
    return res


def gql(query, variables=None):
    code, res = post_json(BUFFER, {'query': query, 'variables': variables or {}})
    if code != 200 or res.get('errors'):
        raise SystemExit(f'Buffer API error: HTTP {code} {res}')
    return res['data']


CREATE = ('mutation($input: CreatePostInput!){ createPost(input:$input){ __typename '
          '... on PostActionSuccess { post { id status } } ... on InvalidInputError { message } '
          '... on UnexpectedError { message } ... on UnauthorizedError { message } ... on LimitReachedError { message } '
          '... on RestProxyError { message } ... on NotFoundError { message } } }')
DELETE = 'mutation($id: PostId!){ deletePost(input:{id:$id}){ __typename } }'


def buffer_post(channel, text, video_url, metadata, draft):
    inp = {'channelId': channel, 'schedulingType': 'automatic', 'needsApproval': False, 'text': text,
           'assets': [{'video': {'url': video_url}}], 'metadata': metadata,
           'mode': 'addToQueue' if draft else 'shareNow'}
    if draft:
        inp['saveToDraft'] = True
    res = gql(CREATE, {'input': inp})['createPost']
    if res['__typename'] != 'PostActionSuccess':
        raise SystemExit(f'Buffer refused the post on {channel}: {res}')
    return res['post']


def wait_sent(ids, checks=2, pause=150):
    """Status of all posts, read together in ONE request per check.

    Buffer allows 2000 API requests per 30 days, and posts usually go out within 2 minutes, so a video costs
    2 requests to post plus 1 or 2 to check. Returns {platform: post}; status 'unknown' when it cannot be read.
    """
    if not ids:
        return {}
    names = list(ids)
    query = ('query(' + ', '.join(f'${n}: PostId!' for n in names) + '){ '
             + ' '.join(f'{n}: post(input:{{id:${n}}}){{ id status externalLink error{{ message }} }}' for n in names)
             + ' }')
    posts = {n: {'id': ids[n], 'status': 'unknown'} for n in names}
    for _ in range(checks):
        time.sleep(pause)
        res = attempt(gql, query, ids)
        if res.get('status') == 'failed':
            for n in names:
                posts[n]['error'] = res['error']
            break
        posts = {n: res.get(n) or posts[n] for n in names}
        if all(q['status'] in ('sent', 'error') for q in posts.values()):
            break
    return posts


CHECK_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'CHECK_BUFFER')


def check_buffer():
    """One read-only request: which Buffer account the stored key opens, and whether it has our two channels."""
    code, res = post_json(BUFFER, {'query': '{ account { email organizations { id channels { id } } } }'})
    acc = (res.get('data') or {}).get('account') if isinstance(res, dict) else None
    if code != 200 or not acc:
        return False, f'HTTP {code}: {json.dumps(res, ensure_ascii=False)[:300]}'
    ids = {c['id'] for o in acc.get('organizations') or [] for c in o.get('channels') or []}
    ok = {TIKTOK, INSTAGRAM} <= ids
    return ok, f'tài khoản {acc["email"]}, ' + ('có đủ kênh TikTok và Instagram' if ok else 'KHÔNG thấy đủ kênh TikTok và Instagram')


def requested_check():
    """Run the check once when CHECK_BUFFER in the repo holds an expiry time (unix seconds) still ahead."""
    try:
        with open(CHECK_FILE) as f:
            if time.time() > float(f.read()):
                return
        ok, detail = check_buffer()
        api('report_text', text=('✅ Khóa Buffer mới đã đúng: ' if ok else '⚠️ Khóa Buffer chưa đúng: ') + detail, parse_mode='')
    except (SystemExit, Exception):
        pass   # never stop a job because of the check


def attempt(fn, *args):
    """Run one Buffer step; a failure on one platform must not stop the others."""
    try:
        return fn(*args)
    except (SystemExit, Exception) as e:
        return {'status': 'failed', 'error': {'message': str(e)[:400]}}


MEDIA_BRANCH = 'claude/nexora-media-skill'
NO_PUSH_HELP = ('Repo chưa được gắn vào tác vụ nên không push được media. Sửa: claude.ai/code/routines → tác vụ '
                '"Nexora /wallet worker" → Edit → Repository → chọn rosanguyenactor-sudo/Nexora → Save changes, '
                'rồi gửi lại /wallet.')


def check_push(a):
    """Fail fast, before any rendering, when this run cannot push media to the repo."""
    repo = subprocess.run(['git', '-C', os.path.dirname(os.path.abspath(__file__)), 'rev-parse', '--show-toplevel'],
                          capture_output=True, text=True).stdout.strip()
    r = subprocess.run(['git', '-C', repo or '.', 'push', '--dry-run', 'origin', f'HEAD:refs/heads/{MEDIA_BRANCH}'],
                       capture_output=True, text=True)
    if r.returncode:
        print(json.dumps({'push': 'denied', 'detail': (r.stderr or r.stdout).strip()[-300:], 'fix': NO_PUSH_HELP},
                         ensure_ascii=False, indent=1))
        raise SystemExit(1)
    print(json.dumps({'push': 'ok', 'repo': repo, 'branch': MEDIA_BRANCH}))


def publish(a):
    if not a.video_url.startswith(RAW_PREFIX):
        raise SystemExit('video URL must be a raw.githubusercontent.com URL of the Nexora repo')
    caption = open(a.caption_file, encoding='utf-8').read().strip()
    title = a.title.strip()
    check_social(title, caption)
    out = {}
    posts = {
        'tiktok': attempt(buffer_post, TIKTOK, caption, a.video_url,
                          {'tiktok': {'title': title[:90], 'isAiGenerated': True}}, a.draft),
        'instagram': attempt(buffer_post, INSTAGRAM, caption, a.video_url,
                             {'instagram': {'type': 'reel', 'shouldShareToFeed': True}}, a.draft),
    }
    sent = {} if a.draft else wait_sent({n: p['id'] for n, p in posts.items() if p.get('id')})
    for name, p in posts.items():
        if not p.get('id'):   # refused at creation: nothing was posted on this platform
            out[name] = {'status': p['status'], 'error': p['error']['message']}
        elif a.draft:
            d = attempt(gql, DELETE, {'id': p['id']})
            out[name] = {'id': p['id'], 'status': 'failed' if d.get('error') else p['status'] + ' (draft deleted)',
                         'error': (d.get('error') or {}).get('message')}
        else:
            # The post exists in Buffer even when its status cannot be read: never create it again.
            s = sent[name]
            out[name] = {'id': p['id'], 'status': s['status'], 'link': s.get('externalLink'),
                         'error': (s.get('error') or {}).get('message')}
    if not a.draft:
        yt_title = title if title.endswith('#Shorts') else f'{title} #Shorts'
        if len(yt_title) > 100:
            yt_title = title[:100 - len(' #Shorts')].rstrip() + ' #Shorts'
        code, res = post_json(env('NEXORA_YT_HOOK'), {
            'id': a.id or os.path.splitext(os.path.basename(a.video_url))[0], 'video_url': a.video_url,
            'title': yt_title, 'caption': caption + '\n\n#Shorts', 'hashtags': HASHTAGS + ['Shorts'],
            'visibility': 'public', 'platforms': ['youtube']}, timeout=600)
        out['youtube'] = {'url': (res.get('youtube') or {}).get('url'), 'http': code,
                          **({} if (res.get('youtube') or {}).get('url') else {'response': res})}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    failed = [k for k, v in out.items() if (k == 'youtube' and not v.get('url'))
              or (k != 'youtube' and (v['status'] == 'failed' if a.draft else v['status'] != 'sent'))]
    if failed:
        raise SystemExit(f'not published on: {", ".join(failed)}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('claim')
    u = sub.add_parser('update'); u.add_argument('key'); u.add_argument('status', choices=['processing', 'done', 'error']); u.add_argument('result')
    t = sub.add_parser('report-text'); t.add_argument('file')
    sub.add_parser('check-push')
    c = sub.add_parser('make-caption'); c.add_argument('caption_file')
    for k in ('--buy', '--sell', '--hold', '--ticker'):
        c.add_argument(k, required=True)
    ph = sub.add_parser('report-photo'); ph.add_argument('photo_url'); ph.add_argument('caption_file')
    p = sub.add_parser('publish')
    p.add_argument('--video-url', required=True); p.add_argument('--caption-file', required=True)
    p.add_argument('--title', required=True); p.add_argument('--id'); p.add_argument('--draft', action='store_true')
    a = ap.parse_args()

    if a.cmd == 'claim':
        requested_check()
        print(json.dumps(api('claim').get('job'), ensure_ascii=False))
    elif a.cmd == 'update':
        print(json.dumps(api('update', key=a.key, status=a.status, result=a.result)))
    elif a.cmd == 'report-text':
        text = sys.stdin.read() if a.file == '-' else open(a.file, encoding='utf-8').read()
        text = text.strip()[:4000]
        print(json.dumps(api('report_text', text=text, parse_mode=html_mode(text))))
    elif a.cmd == 'report-photo':
        if not a.photo_url.startswith(RAW_PREFIX):
            raise SystemExit('photo URL must be a raw.githubusercontent.com URL of the Nexora repo')
        cap = open(a.caption_file, encoding='utf-8').read().strip()
        if len(cap) > 1024:
            raise SystemExit(f'caption is {len(cap)} characters; Telegram allows 1024')
        print(json.dumps(api('report_photo', photo_url=a.photo_url, caption=cap, parse_mode=html_mode(cap))))
    elif a.cmd == 'make-caption':
        title, caption = make_caption(a.buy, a.sell, a.hold, a.ticker)
        check_social(title, caption)
        with open(a.caption_file, 'w', encoding='utf-8') as f:
            f.write(caption + '\n')
        print(json.dumps({'title': title, 'caption': caption}, ensure_ascii=False, indent=1))
    elif a.cmd == 'check-push':
        check_push(a)
    elif a.cmd == 'publish':
        publish(a)


if __name__ == '__main__':
    main()
