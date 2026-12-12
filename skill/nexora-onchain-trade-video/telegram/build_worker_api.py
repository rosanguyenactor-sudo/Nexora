"""Make blueprint for the NEXORA worker API: one custom webhook the hourly worker calls with curl,
so the worker needs no Make connector.

    python3 build_worker_api.py <telegram_connection_id> <webhook_id> <token>  > worker_api.json

Body (JSON): {"token": "...", "action": "...", ...}
  ping                                   → {"ok":true,"owner":"set|missing"}
  claim                                  → oldest job with status "queued" is set to "processing" and returned:
                                           {"ok":true,"job":{"key","chat_id","pair_url","wallet","created"}} or {"ok":true,"job":null}
  update  key, status, result            → status must be processing | done | error; {"ok":true,"key":...}
  report_photo  photo_url, caption [, parse_mode "HTML"] → PnL photo to the owner's chat (photo_url must be a raw.githubusercontent.com
                                           URL of the repo; caption cut to 1024); {"ok":true,"message_id":...,"entities":"text_link,custom_emoji,..."}
  report_text   text [, parse_mode "HTML"]             → text message to the owner's chat; {"ok":true,"message_id":...}
A wrong token gets HTTP 403. Messages only ever go to the owner chat (data store record "owner"), never to a channel.
Keep the webhook URL and the token out of the repository: they live only in the scheduled task's prompt.
"""
import json, sys

CONN, HOOK, TOKEN = int(sys.argv[1]), int(sys.argv[2]), sys.argv[3]
DS = 226103
RAW_PREFIX = 'https://raw.githubusercontent.com/rosanguyenactor-sudo/'

def c(a, o, b=None):
    d = {'a': a, 'o': o}
    if b is not None: d['b'] = b
    return d

AUTH = c('{{1.token}}', 'text:equal', TOKEN)
def act(name): return c('{{1.action}}', 'text:equal', name)
def flt(name, *groups): return {'name': name, 'conditions': [list(g) for g in groups]}

def respond(mid, body, status=200):
    return {'id': mid, 'module': 'gateway:WebhookRespond', 'version': 1, 'parameters': {},
            'mapper': {'status': status, 'body': body,
                       'headers': [{'key': 'Content-Type', 'value': 'application/json'}]},
            'metadata': {'designer': {'x': 0, 'y': 0}}}

def update(mid, key, data):
    return {'id': mid, 'module': 'datastore:UpdateRecord', 'version': 1, 'parameters': {'datastore': DS},
            'mapper': {'key': key, 'upsert': False, 'overwriteArrays': False, 'data': data},
            'metadata': {'designer': {'x': 0, 'y': 0}}}

J = '{"ok":true,"job":{"key":"{{20.key}}","chat_id":"{{20.data.chat_id}}","pair_url":"{{20.data.pair_url}}","wallet":"{{20.data.wallet}}","created":"{{20.data.created}}"}}'

claim_router = {'id': 21, 'module': 'builtin:BasicRouter', 'version': 1, 'mapper': None,
                'metadata': {'designer': {'x': 0, 'y': 0}}, 'routes': [
    {'flow': [dict(update(22, '{{20.key}}', {'status': 'processing', 'updated': '{{now}}'}),
                   filter=flt('có việc', [c('{{20.key}}', 'exist')])),
              respond(23, J)]},
    {'flow': [dict(respond(24, '{"ok":true,"job":null}'),
                   filter=flt('hàng đợi trống', [c('{{20.key}}', 'notexist')]))]},
]}

routes = [
    {'flow': [dict(respond(70, '{"ok":false,"error":"forbidden"}', 403),
                   filter=flt('sai token', [c('{{1.token}}', 'text:notequal', TOKEN)]))]},
    {'flow': [dict(respond(60, '{"ok":true,"owner":"{{if(2.chat_id; "set"; "missing")}}"}'),
                   filter=flt('ping', [AUTH, act('ping')]))]},
    {'flow': [
        {'id': 20, 'module': 'datastore:SearchRecord', 'version': 1,
         'parameters': {'datastore': DS, 'continueWhenNoRes': True, 'limit': 1},
         'mapper': {'filter': [[c('status', 'text:equal', 'queued')]], 'sort': [{'key': 'created', 'order': 1}]},
         'filter': flt('claim', [AUTH, act('claim')]), 'metadata': {'designer': {'x': 0, 'y': 0}}},
        claim_router]},
    {'flow': [
        dict(update(30, '{{1.key}}', {'status': '{{1.status}}', 'result': '{{1.result}}', 'updated': '{{now}}'}),
             filter=flt('update', *[[AUTH, act('update'), c('{{1.key}}', 'text:startwith', 'job_'),
                                     c('{{1.status}}', 'text:equal', s)] for s in ('processing', 'done', 'error')])),
        respond(31, '{"ok":true,"key":"{{30.key}}"}')]},
    {'flow': [
        {'id': 40, 'module': 'telegram:SendPhoto', 'version': 1, 'parameters': {'__IMTCONN__': CONN},
         'filter': flt('report_photo', [AUTH, act('report_photo'), c('{{2.chat_id}}', 'exist'),
                                        c('{{1.photo_url}}', 'text:startwith', RAW_PREFIX)]),
         'mapper': {'chatId': '{{2.chat_id}}', 'sendType': 'send_byurl', 'httpUrl': '{{1.photo_url}}',
                    'caption': '{{substring(1.caption; 0; 1024)}}', 'parseMode': '{{if(1.parse_mode = "HTML"; "HTML"; "")}}'},
         'metadata': {'designer': {'x': 0, 'y': 0}}},
        respond(41, '{"ok":true,"message_id":"{{40.message_id}}","entities":"{{join(map(ifempty(40.caption_entities; emptyarray); "type"); ",")}}"}')]},
    {'flow': [
        {'id': 50, 'module': 'telegram:SendReplyMessage', 'version': 1, 'parameters': {'__IMTCONN__': CONN},
         'filter': flt('report_text', [AUTH, act('report_text'), c('{{2.chat_id}}', 'exist'), c('{{1.text}}', 'exist')]),
         'mapper': {'chatId': '{{2.chat_id}}', 'text': '{{1.text}}', 'parseMode': '{{if(1.parse_mode = "HTML"; "HTML"; "")}}', 'disableWebPagePreview': True},
         'metadata': {'designer': {'x': 0, 'y': 0}}},
        respond(51, '{"ok":true,"message_id":"{{50.message_id}}","entities":"{{join(map(ifempty(50.entities; emptyarray); "type"); ",")}}"}')]},
]
for i, r in enumerate(routes):
    for j, m in enumerate(r['flow']):
        m['metadata']['designer'] = {'x': 900 + 300 * j, 'y': -750 + 300 * i}
claim_router['routes'][0]['flow'][0]['metadata']['designer'] = {'x': 1800, 'y': -300}
claim_router['routes'][0]['flow'][1]['metadata']['designer'] = {'x': 2100, 'y': -300}
claim_router['routes'][1]['flow'][0]['metadata']['designer'] = {'x': 1800, 'y': -150}

bp = {
    'name': 'NEXORA | Worker API (webhook cho worker hằng giờ)',
    'flow': [
        {'id': 1, 'module': 'gateway:CustomWebHook', 'version': 1, 'parameters': {'hook': HOOK, 'maxResults': 1},
         'mapper': {}, 'metadata': {'designer': {'x': 0, 'y': 0}}},
        {'id': 2, 'module': 'datastore:GetRecord', 'version': 1, 'parameters': {'datastore': DS},
         'mapper': {'key': 'owner', 'returnWrapped': False}, 'metadata': {'designer': {'x': 300, 'y': 0}}},
        {'id': 3, 'module': 'builtin:BasicRouter', 'version': 1, 'mapper': None, 'routes': routes,
         'metadata': {'designer': {'x': 600, 'y': 0}}},
    ],
    'metadata': {'instant': True, 'version': 1, 'designer': {'orphans': []},
                 'scenario': {'dlq': False, 'slots': None, 'dataloss': False, 'maxErrors': 3, 'autoCommit': True,
                              'roundtrips': 1, 'sequential': False, 'confidential': False, 'freshVariables': False,
                              'autoCommitTriggerLast': True}},
}
json.dump(bp, sys.stdout, ensure_ascii=False)
