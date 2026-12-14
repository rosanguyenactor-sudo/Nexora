"""Make blueprints for the Telegram task bot (@Nexora222_bot).

    python3 build_blueprints.py <telegram_connection_id> <telegram_hook_id>

Writes intake.json, sender.json, set_commands.json next to this file.
- intake:       Telegram Watch Updates → parse /wallet <dexscreener link> <wallet> → queue a job in the data store → reply
                → (with a fire connection) start the worker task at once through its API trigger.
Usage: build_blueprints.py <telegram connection id> <telegram hook id> [<fire HTTP API-key connection id>]
- sender:       on-demand: send the PnL photo + caption and a text message to a chat (used by the worker to report results).
- set_commands: on-demand: registers /wallet, /status, /help in the bot's command menu (setMyCommands)
                and sends the owner the persistent /wallet button keyboard.
Only the owner may queue jobs: the first chat that sends /start claims the bot (record "owner" in the data store).
"""
import json, os, sys

CONN = int(sys.argv[1]) if len(sys.argv) > 1 else 0
HOOK = int(sys.argv[2]) if len(sys.argv) > 2 else 0
# Optional: Make HTTP "API key" connection (header "Authorization: Bearer <token>") holding the API-trigger token of
# the Claude Code scheduled task "Nexora /wallet worker". With it, every queued job starts the worker at once.
FIRE_CONN = int(sys.argv[3]) if len(sys.argv) > 3 else 0
FIRE_URL = 'https://api.anthropic.com/v1/claude_code/routines/trig_01PtWgnUuXfeAPYhGNQbB9A9/fire'
DS = 226103                      # data store "NEXORA — /wallet jobs"
HERE = os.path.dirname(os.path.abspath(__file__))

TEXT, CHAT, MID = '{{1.message.text}}', '{{1.message.chat.id}}', '{{1.message.message_id}}'
PAIR, WALLET = '{{3.pair}}', '{{4.wallet}}'
OWNER, OSTATE = '{{5.chat_id}}', '{{5.status}}'
PAIR_URL = 'https://dexscreener.com/solana/' + PAIR

def c(a, o, b=None):
    d = {'a': a, 'o': o}
    if b is not None: d['b'] = b
    return d

IS_OWNER = c(CHAT, 'text:equal', OWNER)
IS_WALLET = c(TEXT, 'text:startwith:ci', '/wallet')
NOT_CMD = c(TEXT, 'text:notstartwith', '/')
HAS_BOTH = [c(PAIR, 'exist'), c(WALLET, 'exist'), c(WALLET, 'text:notequal', PAIR)]
SAME = c(WALLET, 'text:equal', PAIR)   # the pair address was taken as the wallet

# Persistent reply keyboard shown under the owner's chat: tapping a button sends its text as a message.
KEYBOARD = json.dumps({'keyboard': [[{'text': '/wallet'}], [{'text': '/status'}, {'text': '/help'}]],
                       'resize_keyboard': True, 'is_persistent': True,
                       'input_field_placeholder': 'Bấm /wallet hoặc gửi link DexScreener + ví'}, ensure_ascii=False)

def reply(mid, text, flt=None, preview=False, kb=True, chat=CHAT):
    m = {'id': mid, 'module': 'telegram:SendReplyMessage', 'version': 1,
         'parameters': {'__IMTCONN__': CONN},
         'mapper': {'chatId': chat, 'text': text, 'parseMode': '', 'disableWebPagePreview': not preview},
         'metadata': {'designer': {'x': 0, 'y': 0}}}
    if kb:
        m['mapper'].update({'replyMarkupAssembleType': 'reply_markup_enter', 'replyMarkup': KEYBOARD})
    if flt: m['filter'] = flt
    return m

def put(mid, key, data, overwrite=True, flt=None):
    m = {'id': mid, 'module': 'datastore:AddRecord', 'version': 1,
         'parameters': {'datastore': DS},
         'mapper': {'key': key, 'overwrite': overwrite, 'data': data},
         'metadata': {'designer': {'x': 0, 'y': 0}}}
    if flt: m['filter'] = flt
    return m

HELP = ('🤖 Nexora AI · bot giao việc\n\n'
        '👇 Bấm nút /wallet bên dưới, rồi gửi link DexScreener + địa chỉ ví.\n'
        'Hoặc gõ một lần: /wallet <link DexScreener> <địa chỉ ví>\n'
        '→ Claude làm video on-chain + ảnh PnL, đăng TikTok · Instagram · YouTube và gửi PnL + caption về đây.\n\n'
        '/status: xem các việc đang chờ.')

def fire(mid, key_ref):
    """Start the worker task now (Claude Code API trigger). 4xx/5xx do not stop the route; a network error skips the rest."""
    return {'id': mid, 'module': 'http:MakeRequest', 'version': 4,
            'parameters': {'authenticationType': 'apiKeyConnection', 'apiKeyAccount': FIRE_CONN},
            'mapper': {'url': FIRE_URL, 'method': 'post',
                       'headers': [{'name': 'anthropic-beta', 'value': 'experimental-cc-routine-2026-04-01'},
                                   {'name': 'anthropic-version', 'value': '2023-06-01'}],
                       'contentType': 'json', 'inputMethod': 'jsonString',
                       'jsonStringBodyContent': '{"text": "New /wallet job queued: ' + key_ref + '"}',
                       'parseResponse': True, 'stopOnHttpError': False, 'timeout': 30, 'allowRedirects': True,
                       'shareCookies': False, 'requestCompressedContent': True},
            'onerror': [{'id': mid + 2, 'module': 'builtin:Ignore', 'version': 1, 'metadata': {'designer': {'x': 0, 'y': 0}}}],
            'metadata': {'designer': {'x': 0, 'y': 0}}}

def job_route(first_id, flt, name):
    key = 'job_{{formatDate(now; "YYYYMMDD-HHmmss")}}'
    key_ref = f'{{{{{first_id}.key}}}}'
    head = f'✅ Đã nhận việc {key_ref}\n💎 Cặp: {PAIR_URL}\n👛 Ví: {WALLET}\n\n'
    flow = [
        put(first_id, key, {'chat_id': CHAT, 'status': 'queued', 'pair_url': PAIR_URL, 'wallet': WALLET,
                            'request_text': TEXT, 'message_id': MID, 'created': '{{now}}', 'updated': '{{now}}', 'result': ''},
            overwrite=False, flt={'name': name, 'conditions': flt}),
        put(first_id + 1, 'owner', {'chat_id': CHAT, 'status': 'idle', 'updated': '{{now}}'}),
    ]
    if not FIRE_CONN:
        flow.append(reply(first_id + 2, head +
              '⏳ Claude sẽ làm video + ảnh PnL và đăng TikTok · Instagram · YouTube trong khoảng 1 giờ. '
              'Kết quả (link bài đăng, ảnh PnL, caption) sẽ gửi lại ở đây.'))
        return {'flow': flow}
    fid = first_id + 5
    flow += [
        reply(first_id + 2, head + '⚙️ Đang khởi động Claude làm video + ảnh PnL và đăng TikTok · Instagram · YouTube. '
                                   'Kết quả (link bài đăng, ảnh PnL, caption) sẽ gửi lại ở đây.'),
        fire(fid, key_ref),
        reply(fid + 1, f'{{{{if({fid}.statusCode < 300; "🚀 Claude đã bắt đầu làm việc này ngay."; '
                       '"⚠️ Chưa khởi động ngay được. Việc vẫn nằm trong hàng đợi, Claude sẽ làm ở lượt kiểm tra hằng giờ tiếp theo.")}}'),
    ]
    return {'flow': flow}

routes = [
    # /start, bot not claimed yet → this chat becomes the owner
    {'flow': [
        put(10, 'owner', {'chat_id': CHAT, 'status': 'idle', 'updated': '{{now}}'},
            flt={'name': '/start, chưa có chủ', 'conditions': [[c(TEXT, 'text:startwith:ci', '/start'), c(OWNER, 'notexist')]]}),
        reply(11, '✅ Đã đăng ký bạn là chủ bot (chat ID ' + CHAT + ').\n\n' + HELP),
    ]},
    # owner: /start or /help
    {'flow': [reply(20, HELP, {'name': 'chủ: /start /help', 'conditions': [
        [IS_OWNER, c(TEXT, 'text:startwith:ci', '/start')], [IS_OWNER, c(TEXT, 'text:startwith:ci', '/help')]]})]},
    # owner: /wallet with link + wallet in one message
    job_route(30, [[IS_OWNER, IS_WALLET] + HAS_BOTH], 'chủ: /wallet đủ link + ví'),
    # owner: /wallet without both → wait for the next message
    {'flow': [
        put(40, 'owner', {'chat_id': CHAT, 'status': 'awaiting_input', 'updated': '{{now}}'},
            flt={'name': '/wallet thiếu link hoặc ví', 'conditions': [[IS_OWNER, IS_WALLET, c(PAIR, 'notexist')], [IS_OWNER, IS_WALLET, c(WALLET, 'notexist')], [IS_OWNER, IS_WALLET, SAME]]}),
        reply(41, '📩 Gửi cho tôi link DexScreener và địa chỉ ví (hoặc link Solscan của ví) trong cùng một tin nhắn, ví dụ:\n'
                  'https://dexscreener.com/solana/<pair> <địa chỉ ví>'),
    ]},
    # owner: follow-up message after /wallet
    job_route(50, [[IS_OWNER, NOT_CMD, c(OSTATE, 'text:equal', 'awaiting_input')] + HAS_BOTH], 'chủ: tin nhắn sau /wallet'),
    # owner: follow-up message that is still missing something
    {'flow': [reply(60, '⚠️ Chưa đọc được đủ link DexScreener (dexscreener.com/solana/…) và địa chỉ ví Solana. Gửi lại giúp tôi nhé.',
                    {'name': 'chủ: tin nhắn sau /wallet còn thiếu', 'conditions': [
                        [IS_OWNER, NOT_CMD, c(OSTATE, 'text:equal', 'awaiting_input'), c(PAIR, 'notexist')],
                        [IS_OWNER, NOT_CMD, c(OSTATE, 'text:equal', 'awaiting_input'), c(WALLET, 'notexist')],
                        [IS_OWNER, NOT_CMD, c(OSTATE, 'text:equal', 'awaiting_input'), SAME]]})]},
    # owner: /status → the worker answers on its next run; here we only acknowledge
    {'flow': [reply(70, '📋 Claude làm các việc theo thứ tự trong hàng đợi và báo về đây khi xong từng việc.',
                    {'name': 'chủ: /status', 'conditions': [[IS_OWNER, c(TEXT, 'text:startwith:ci', '/status')]]})]},
    # owner: anything else while idle → help
    {'flow': [reply(80, HELP, {'name': 'chủ: tin nhắn khác', 'conditions': [[
        IS_OWNER, NOT_CMD, c(OSTATE, 'text:notequal', 'awaiting_input')]]})]},
    # someone else → private bot
    {'flow': [reply(90, '🔒 Đây là bot riêng của Nexora AI. Liên hệ: t.me/mrpumpsolana', kb=False, flt=
                    {'name': 'người lạ', 'conditions': [[c(OWNER, 'exist'), c(CHAT, 'text:notequal', OWNER)]]})]},
]

intake = {
    'name': 'NEXORA | Telegram @Nexora222_bot → /wallet (nhận việc)',
    'flow': [
        {'id': 1, 'module': 'telegram:WatchUpdates', 'version': 1, 'parameters': {'__IMTHOOK__': HOOK}, 'mapper': {},
         'metadata': {'designer': {'x': 0, 'y': 0}}},
        {'id': 3, 'module': 'regexp:Parser', 'version': 1,
         'parameters': {'pattern': 'dexscreener\\.com/solana/(?<pair>[1-9A-HJ-NP-Za-km-z]{32,48})', 'global': False,
                        'sensitive': False, 'multiline': False, 'singleline': False, 'continueWhenNoRes': True},
         'mapper': {'text': TEXT}, 'metadata': {'designer': {'x': 300, 'y': 0}}},
        {'id': 4, 'module': 'regexp:Parser', 'version': 1,
         'parameters': {'pattern': '(?:solscan\\.io/(?:account|address)/|explorer\\.solana\\.com/address/|gmgn\\.ai/sol/address/|(?<![1-9A-HJ-NP-Za-km-z/]))(?<wallet>[1-9A-HJ-NP-Za-km-z]{32,44})(?![1-9A-HJ-NP-Za-km-z])', 'global': False,
                        'sensitive': True, 'multiline': False, 'singleline': False, 'continueWhenNoRes': True},
         'mapper': {'text': TEXT}, 'metadata': {'designer': {'x': 600, 'y': 0}}},
        {'id': 5, 'module': 'datastore:GetRecord', 'version': 1, 'parameters': {'datastore': DS},
         'mapper': {'key': 'owner', 'returnWrapped': False}, 'metadata': {'designer': {'x': 900, 'y': 0}}},
        {'id': 6, 'module': 'builtin:BasicRouter', 'version': 1, 'mapper': None, 'routes': routes,
         'metadata': {'designer': {'x': 1200, 'y': 0}}},
    ],
    'metadata': {'instant': True, 'version': 1, 'designer': {'orphans': []},
                 'scenario': {'dlq': False, 'slots': None, 'dataloss': False, 'maxErrors': 3, 'autoCommit': True,
                              'roundtrips': 1, 'sequential': True, 'confidential': False, 'freshVariables': False,
                              'autoCommitTriggerLast': True}},
}
# lay the router branches out vertically so the scenario is readable in the editor
for i, r in enumerate(routes):
    for j, m in enumerate(r['flow']):
        m['metadata']['designer'] = {'x': 1500 + 300 * j, 'y': -1200 + 300 * i}

sender = {
    'name': 'NEXORA | Gửi kết quả → @Nexora222_bot',
    'flow': [
        {'id': 1, 'module': 'scenario-service:StartSubscenario', 'version': 2, 'metadata': {'designer': {'x': 0, 'y': 0}}},
        {'id': 2, 'module': 'builtin:BasicRouter', 'version': 1, 'mapper': None, 'metadata': {'designer': {'x': 300, 'y': 0}}, 'routes': [
            {'flow': [{'id': 3, 'module': 'telegram:SendPhoto', 'version': 1, 'parameters': {'__IMTCONN__': CONN},
                       'filter': {'name': 'có ảnh', 'conditions': [[c('{{1.photo_url}}', 'exist')]]},
                       'mapper': {'chatId': '{{1.chat_id}}', 'sendType': 'send_byurl', 'httpUrl': '{{1.photo_url}}',
                                  'caption': '{{substring(1.caption; 0; 1024)}}', 'parseMode': ''},
                       'metadata': {'designer': {'x': 600, 'y': -150}}}]},
            {'flow': [{'id': 4, 'module': 'telegram:SendReplyMessage', 'version': 1, 'parameters': {'__IMTCONN__': CONN},
                       'filter': {'name': 'có tin nhắn', 'conditions': [[c('{{1.text}}', 'exist')]]},
                       'mapper': {'chatId': '{{1.chat_id}}', 'text': '{{1.text}}', 'parseMode': '', 'disableWebPagePreview': False},
                       'metadata': {'designer': {'x': 600, 'y': 150}}}]},
        ]},
    ],
    'metadata': {'instant': False, 'version': 1, 'designer': {'orphans': []},
                 'scenario': {'dlq': False, 'slots': None, 'dataloss': False, 'maxErrors': 3, 'autoCommit': True,
                              'roundtrips': 1, 'sequential': False, 'confidential': False}},
    'interface': {'input': [{'name': 'chat_id', 'type': 'text'}, {'name': 'photo_url', 'type': 'text'},
                            {'name': 'caption', 'type': 'text'}, {'name': 'text', 'type': 'text'}], 'output': []},
}

commands = [{'command': 'wallet', 'description': 'Giao việc: link DexScreener + địa chỉ ví'},
            {'command': 'status', 'description': 'Xem việc đang chờ'},
            {'command': 'help', 'description': 'Hướng dẫn'}]
set_commands = {
    'name': 'NEXORA | @Nexora222_bot: đăng ký menu lệnh (chạy 1 lần)',
    'flow': [{'id': 1, 'module': 'telegram:UniversalAPICall', 'version': 1, 'parameters': {'__IMTCONN__': CONN},
              'mapper': {'urlMethod': 'setMyCommands', 'method': 'POST', 'bodyType': 'mapped_body',
                         'headers': [{'key': 'Content-Type', 'value': 'application/json'}],
                         'body': json.dumps({'commands': commands}, ensure_ascii=False)},
              'metadata': {'designer': {'x': 0, 'y': 0}}},
             {'id': 2, 'module': 'datastore:GetRecord', 'version': 1, 'parameters': {'datastore': DS},
              'mapper': {'key': 'owner', 'returnWrapped': False}, 'metadata': {'designer': {'x': 300, 'y': 0}}},
             dict(reply(3, '⌨️ Đã thêm nút giao việc bên dưới khung chat:\n'
                           '• /wallet: giao việc mới (bot sẽ hỏi link DexScreener + ví)\n'
                           '• /status: xem việc đang chờ\n'
                           '• /help: hướng dẫn', chat='{{2.chat_id}}',
                        flt={'name': 'đã có chủ', 'conditions': [[c('{{2.chat_id}}', 'exist')]]}),
                  metadata={'designer': {'x': 600, 'y': 0}})],
    'metadata': {'instant': False, 'version': 1, 'designer': {'orphans': []},
                 'scenario': {'dlq': False, 'slots': None, 'dataloss': False, 'maxErrors': 3, 'autoCommit': True,
                              'roundtrips': 1, 'sequential': False, 'confidential': False}},
}

for name, bp in (('intake', intake), ('sender', sender), ('set_commands', set_commands)):
    json.dump(bp, open(os.path.join(HERE, name + '.json'), 'w'), ensure_ascii=False, indent=1)
    print(name, len(json.dumps(bp)))
