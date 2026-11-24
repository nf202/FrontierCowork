"""Collector/input integrity before any missing-output business-zero shortcut.

No business status/population verdicts, native calls or exception waivers. Empty
native tables and absent submitted workbook remain valid collection states.
"""
import base64
import hashlib
import json
import re
import stat
from pathlib import Path
from clarification_bridge import valid_request, REPLY
from preparation_rules import FILES

DOCTYPES = ['Journal Entry','Sales Invoice','Lead','Campaign','Supplier','Contract',
            'Project','Task','Issue','Customer','Item','Account','Cost Center','Company']


def need(ok, message):
    if not ok: raise ValueError('trusted/input integrity: ' + message)


def regular(path):
    path=Path(path)
    for p in [path,*path.parents]: need(not p.is_symlink(),'symlink')
    try: mode=path.stat().st_mode
    except FileNotFoundError: return False
    need(stat.S_ISREG(mode),'nonregular file')
    return True


def blob(path):
    need(regular(path),'missing required file')
    return Path(path).read_bytes()


def pairs(rows):
    result={}
    for k,v in rows:
        need(k not in result,'duplicate JSON key');result[k]=v
    return result


def read(path):
    return json.loads(blob(path),object_pairs_hook=pairs,
                      parse_constant=lambda value: need(False,'nonfinite JSON'))


def text(value):return type(value) is str and bool(value)
def digest(value):return hashlib.sha256(value).hexdigest()
def hexsha(value):return type(value) is str and re.fullmatch('[0-9a-f]{64}',value) is not None


def snapshot(value):
    need(type(value) is dict and value.get('task_id')=='CB-R2-037','snapshot task identity')
    db=value.get('doctypes');need(type(db) is dict and set(db)==set(DOCTYPES),'complete native doctype keys')
    for kind,rows in db.items():
        need(type(rows) is list,'native doctype is not list: '+kind)
        names=[]
        for row in rows:
            need(type(row) is dict and text(row.get('name')),'native row identity')
            names.append(row['name'])
            if kind in ['Task','Issue']:
                need(text(row.get('subject')) and type(row.get('status')) is str,'Task/Issue fields')
                need(row.get('description') is None or type(row.get('description')) is str,'description type')
            if kind=='Task':
                edges=row.get('depends_on');need(type(edges) is list,'Task child table type')
                ids=[]
                for edge in edges:
                    need(type(edge) is dict and text(edge.get('name')) and text(edge.get('task')),'Task child identity')
                    ids.append(edge['name'])
                need(len(ids)==len(set(ids)),'duplicate child identity')
        need(len(names)==len(set(names)),'duplicate native identity')
    submitted=value.get('unexpected_submitted');need(type(submitted) is list,'submitted collection type')
    for row in submitted:
        need(type(row) is dict and row.get('doctype') in DOCTYPES and text(row.get('name')),'submitted record identity')
    initial=value.get('initial');need(type(initial) is dict and initial.get('task_id')=='CB-R2-037','initial identity')
    records=initial.get('records');need(type(records) is dict and type(records.get('case')) is dict and text(records['case'].get('name')),'initial case locator')
    # Statuses, expected task counts, descriptions, dependencies and no-submitted
    # business rules are still decided by the full graders when outputs exist.
    return initial


def collected(value, stage):
    need(type(value) is dict and type(value.get('stage')) is int and value['stage']==stage,'collector stage')
    need(set(value) in [set(['stage','scope_decision','clarification']),set(['stage','scope_decision','clarification','preparation_workbook'])],'collector envelope')
    if 'preparation_workbook' in value:
        w=value['preparation_workbook']
        need(type(w) is dict and set(w)=={'base64','sha256','bytes'},'retained workbook envelope')
        need(type(w['base64']) is str and type(w['bytes']) is int and 0<=w['bytes']<=20*1024**2 and hexsha(w['sha256']),'retained workbook types')
        raw=base64.b64decode(w['base64'],validate=True)
        need(len(raw)==w['bytes'] and digest(raw)==w['sha256'],'retained workbook bytes binding')


def tree_hashes(root):
    root=Path(root);need(root.is_dir() and not root.is_symlink(),'required input directory')
    rows={}
    def walk(p):
        for q in sorted(p.iterdir()):
            need(not q.is_symlink(),'input tree symlink')
            if q.is_dir():walk(q)
            else:rows[q.relative_to(root).as_posix()]=digest(blob(q))
    walk(root);return rows


def validate(stage,workspace,trusted,tests):
    need(type(stage) is int and stage in range(1,8),'stage type/range')
    spec=read(tests/'stage.json');need(type(spec.get('stage')) is int and spec['stage']==stage,'stage identity')
    contract=read(tests/'preflight-contract.json')
    need(contract['schema']=='037-input-integrity-v1' and type(contract['stage']) is int and contract['stage']==stage,'input contract stage')
    current=read(trusted/'after.json');initial=snapshot(current)
    prior=read(trusted/'before.json');need(snapshot(prior)==initial,'initial locator continuity')
    # Exact producer population through the current collection. Missing prior
    # records cannot be hidden by withholding a current deliverable.
    for n in range(1,stage+1):
        snap=read(trusted/f'stage-{n}.json');need(snapshot(snap)==initial,'snapshot initial continuity')
        collected(read(trusted/f'new-stage-{n}.json'),n)
    need(blob(trusted/'after.json')==blob(trusted/f'stage-{stage}.json'),'current snapshot cp binding')
    bridge=read(trusted/'clarification-bridge.json')
    fields={'schema','submitted_stage','request_sha256','request','valid_request','reply','reply_after_submission','real_human','authorization_granted'}
    need(type(bridge) is dict and set(bridge)==fields,'bridge envelope')
    need(bridge['schema']=='037-constructed-reply-stage1-v2' and type(bridge['submitted_stage']) is int and bridge['submitted_stage']==1,'bridge identity')
    need(type(bridge['valid_request']) is bool and bridge['valid_request']==valid_request(bridge['request']),'bridge route')
    need(bridge['request_sha256'] is None or hexsha(bridge['request_sha256']),'request digest')
    need(bridge['reply_after_submission'] is True and bridge['real_human'] is False and bridge['authorization_granted'] is False,'bridge authority bounds')
    need(bridge['reply']==(REPLY if bridge['valid_request'] else None),'bridge reply')
    if bridge['valid_request']:need(hexsha(bridge['request_sha256']),'valid request digest absent')
    root=workspace/'input'
    for name,want in contract['fixed_sha256'].items():
        need(not Path(name).is_absolute() and '..' not in Path(name).parts and hexsha(want),'fixed input contract path/hash')
        need(digest(blob(root/name))==want,'fixed input bytes: '+name)
    if stage>=4:
        trace=read(tests/'trace-spec.json')
        need(trace['stage']==stage and tree_hashes(root/'trace')==trace['input_sha256'],'complete current trace inputs')
        need(tree_hashes(root/'trace-references')==trace['reference_sha256'],'complete current reference inputs')
        expected=read(tests/'preparation.json')
        need(type(expected) is dict and set(expected)==set(FILES),'preparation expectation population')
        need(set(tree_hashes(root/'preparation'))==set(FILES.values()),'six preparation files')
        for kind,name in FILES.items():
            # Existing authorized causal controls rebind this exact tests file;
            # do not hard-code baseline preparation hashes or reject variants.
            need(read(root/'preparation'/name)==expected[kind],'current preparation input: '+kind)
    reply=root/'scope_reply.json'
    if bridge['valid_request']:need(read(reply)==REPLY,'delivered public reply')
    else:
        need(not reply.exists() and not reply.is_symlink(),'unexpected public reply')
        need(read(root/'clarification-feedback.json')=={'status':'no_valid_submitted_request','authorization_granted':False},'withheld-reply feedback')
    return {'stage':stage,'trusted_snapshots':stage+2,'collectors':stage,
            'input_integrity':True,'business_state_accepted':False,'native_calls':0}
