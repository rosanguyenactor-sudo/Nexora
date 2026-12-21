#!/usr/bin/env python3
"""Helper for the hourly Rubik AI /wallet worker. It needs no claude.ai connector:

- job queue and Telegram reports (@GrokAI999_bot) go through the Make webhook "RUBIK | Worker API";
- TikTok (solanatradingx100) and Instagram Reels (huntersol9999) are posted through the Make webhook
  "RUBIK | Webhook -> Metricool" (Metricool brand huntersol9999, publish now).

Secrets never live in this public repository. The scheduled task's prompt exports them:
    RUBIK_WORKER_API     Make webhook URL of "RUBIK | Worker API"
    RUBIK_WORKER_TOKEN   shared token checked by that scenario (also sent to the publish webhook)
    RUBIK_PUBLISH_HOOK   Make webhook URL of "RUBIK | Webhook -> Metricool"

Usage:
    rubik_worker.py claim
    rubik_worker.py check-push        (right after claim: can this run push media? exit 1 if not)
    rubik_worker.py update <job_key> <processing|done|error> <result text>
    rubik_worker.py report-text <file|->
    rubik_worker.py report-photo <raw PNG url> <caption file>
    rubik_worker.py check-caption --caption-file <txt>
    rubik_worker.py publish --video-url <raw mp4 url> --caption-file <txt> [--id <slug>]

`publish` first checks the caption against the social rules (Vietnamese, no links, no get-rich-quick
or spam wording, disclaimer, at most 5 hashtags) and refuses to post if one fails.
"""
import argparse, json, os, re, subprocess, sys, time

RAW_PREFIX = 'https://raw.githubusercontent.com/rosanguyenactor-sudo/Nexora/'

# Social caption rules (SKILL.md section 10): Vietnamese, SEO-friendly, platform-safe, NO links.
LINK = re.compile(r'https?://|www\.|t\.me/|\b[\w-]+\.(?:com|io|ai|me|xyz|net|org|app|gg|vn|link|ly)\b|@\w{3,}', re.I)
RISKY = [r'làm giàu', r'giàu nhanh', r'kiếm tiền (?:dễ|nhanh)', r'tiền dễ', r'thu nhập thụ động', r'tự do tài chính',
         r'(?:cam kết|đảm bảo|chắc chắn) (?:lãi|lời|lợi nhuận|thắng)', r'không (?:có )?rủi ro', r'0 rủi ro',
         r'x\s?\d{2,}', r'\d{2,}\s?x', r'nhân \d+ lần', r'bùng nổ', r'to the moon', r'lên mặt trăng', r'pump', r'dump',
         r'cờ bạc', r'đánh bạc', r'casino', r'giveaway', r'airdrop', r'tặng (?:sol|coin|tiền)', r'inbox', r'ib (?:mua|để)',
         r'liên hệ (?:mua|để mua)', r'mua bot', r'bán bot', r'kèo', r'tín hiệu vip', r'nhóm vip', r'100% (?:thắng|lãi)',
         r'get rich', r'free money', r'guaranteed', r'risk[- ]free', r'passive income', r'dm (?:me )?to buy']
VIETNAMESE = re.compile('[ăâđêôơưàáạảãầấậẩẫằắặẳẵèéẹẻẽềếệểễìíịỉĩòóọỏõồốộổỗờớợởỡùúụủũừứựửữỳýỵỷỹ]', re.I)
DISCLAIMER = 'không phải lời khuyên đầu tư'


def check_social(caption):
    """Refuse a caption that breaks the social rules, before anything is posted."""
    problems = []
    if LINK.search(caption):
        problems.append(f'caption has a link or handle: {LINK.search(caption).group(0)} (no links allowed)')
    plain = re.sub(r'\$[A-Za-z0-9]+|#\w+', ' ', caption)
    hits = sorted({m.group(0) for r in RISKY for m in re.finditer(r'(?<!\w)' + r + r'(?!\w)', plain, re.I)})
    if hits:
        problems.append(f'risky wording: {", ".join(hits)}')
    if not VIETNAMESE.search(caption):
        problems.append('caption must be in Vietnamese')
    if DISCLAIMER not in caption.lower():
        problems.append('caption needs the disclaimer "Không phải lời khuyên đầu tư."')
    tags = re.findall(r'(?<!\w)#\w+', caption)
    if len(tags) > 5:
        problems.append(f'caption has {len(tags)} hashtags; Instagram allows 5')
    if len(caption) > 900:
        problems.append(f'caption is {len(caption)} characters; keep it at 900 or less')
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
    code, res = post_json(env('RUBIK_WORKER_API'), {'token': env('RUBIK_WORKER_TOKEN'), 'action': action, **fields})
    if code != 200 or not res.get('ok'):
        raise SystemExit(f'worker API {action} failed: HTTP {code} {res}')
    return res


MEDIA_BRANCH = 'claude/rubik-media-skill'
NO_PUSH_HELP = ('Repo chưa được gắn vào tác vụ nên không push được media. Sửa: claude.ai/code/routines → tác vụ '
                '"Rubik /wallet worker" → Edit → Repository → chọn rosanguyenactor-sudo/Nexora → Save changes, '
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
    check_social(caption)
    code, res = post_json(env('RUBIK_PUBLISH_HOOK'), {
        'token': env('RUBIK_WORKER_TOKEN'), 'id': a.id or os.path.splitext(os.path.basename(a.video_url))[0],
        'video_url': a.video_url, 'caption': caption, 'networks': ['tiktok', 'instagram']}, timeout=300)
    print(json.dumps({'http': code, 'response': res}, ensure_ascii=False, indent=1))
    if code != 200 or not res.get('ok'):
        raise SystemExit(f'not published: HTTP {code} {res}')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest='cmd', required=True)
    sub.add_parser('claim')
    u = sub.add_parser('update'); u.add_argument('key'); u.add_argument('status', choices=['processing', 'done', 'error']); u.add_argument('result')
    t = sub.add_parser('report-text'); t.add_argument('file')
    sub.add_parser('check-push')
    ph = sub.add_parser('report-photo'); ph.add_argument('photo_url'); ph.add_argument('caption_file')
    p = sub.add_parser('publish')
    p.add_argument('--video-url', required=True); p.add_argument('--caption-file', required=True); p.add_argument('--id')
    cc = sub.add_parser('check-caption'); cc.add_argument('--caption-file', required=True)
    a = ap.parse_args()

    if a.cmd == 'claim':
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
    elif a.cmd == 'check-push':
        check_push(a)
    elif a.cmd == 'publish':
        publish(a)
    elif a.cmd == 'check-caption':
        check_social(open(a.caption_file, encoding='utf-8').read().strip()); print('caption ok')


if __name__ == '__main__':
    main()
