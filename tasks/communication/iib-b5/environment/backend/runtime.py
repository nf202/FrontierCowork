"""A staged, source-grounded MCP workbench; future messages and oracle stay server-side."""
from pathlib import Path
import sys,json,copy,secrets,threading,re
from functools import lru_cache
from transport import MailboxError, make_server

def norm(v):
 if isinstance(v,str):return re.sub(r'\s+',' ',v.strip().rstrip('/')).casefold()
 if isinstance(v,list):return sorted([norm(x) for x in v],key=str)
 return v

def score(task,oracle,snapshots):
 rows=[]
 for n,checks in enumerate(oracle['cycles']):
  snap=snapshots[n] if n<len(snapshots) else None
  for i,c in enumerate(checks):
   actual=snap['records'][c['record']]['fields'].get(c['field']) if snap else '__NO_HANDOFF__'
   expected=c['expected'];passed=norm(actual)==norm(expected)
   if 'accepted' in c:passed=any(norm(actual)==norm(x) for x in c['accepted'])
   rows.append(dict(id=f'{n+1}:{c["record"]}.{c["field"]}',cycle=n+1,passed=passed,actual=actual,expected=expected))
  rows.append(dict(id=f'{n+1}:handoff_brief',cycle=n+1,passed=bool(snap and len(snap['brief'].strip())>=200),meaning_scored=False))
 return dict(strict_pass=all(r['passed'] for r in rows),passed=sum(r['passed'] for r in rows),total=len(rows),cycles_completed=len(snapshots),assertions=rows,scope='business state and handoff existence; prose reviewed separately')

class Box:
 def __init__(self,td,out=None):
  self.task=json.loads((td/'task.json').read_text());self.token=secrets.token_urlsafe(32);self.i=0
  self.records={r['id']:copy.deepcopy(r) for r in self.task['records']};self.brief='';self.snapshots=[];self.calls=0;self.out=out;self.lock=threading.RLock();self.closed=False
 def authorized(self,t):return secrets.compare_digest(t,self.token)
 def messages(self):return [m for c in self.task['cycles'][:self.i+1] for m in c['messages']]
 def context(self):
  return dict(task_id=self.task['id'],prompt=self.task['prompt'],cycle=self.i+1,total_cycles=len(self.task['cycles']),time=self.task['cycles'][self.i]['label'],closed=self.closed,protocol='Search and read currently delivered messages, maintain persistent records, and save an English handoff brief for this round. After processing the current batch, call handoff to seal the deliverables and receive the next batch. Continue until closed=true. Undelivered messages cannot be read; do not anticipate future facts. This environment does not send external emails, make payments, or publish software. Null field values mean unknown, and false means unconfirmed or not yet occurred; do not infer that a fact is false in the real world. Each brief must contain at least 200 characters and meet the user requirements. Update existing records directly rather than creating duplicates.')
 def save(self):
  if self.out:
   self.out.mkdir(parents=True,exist_ok=True);(self.out/'state.json').write_text(json.dumps(dict(records=self.records,snapshots=self.snapshots,cycle=self.i+1,closed=self.closed,calls=self.calls),ensure_ascii=False,indent=2))
 def call(self,name,a):
  with self.lock:
   self.calls+=1
   if self.calls>self.task['budget']:raise MailboxError('budget_exceeded','Tool budget exhausted')
   if name=='context':return self.context()
   if name=='search_messages':
    q=a.get('query','').casefold();ms=[m for m in self.messages() if q in (m['subject']+' '+m.get('full_body',m['body'])).casefold()];offset=a.get('offset',0)
    return dict(total=len(ms),messages=[{k:m[k] for k in ('id','subject','medium')} for m in ms[offset:offset+5]],next_offset=offset+5 if len(ms)>offset+5 else None)
   if name=='read_message':
    m=next((m for m in self.messages() if m['id']==a['id']),None)
    if not m:raise MailboxError('not_found','Message not available')
    return m
   if name=='list_records':return [dict(id=r['id'],label=r['label'],revision=r['revision']) for r in self.records.values()]
   if name=='get_record':
    if a['id'] not in self.records:raise MailboxError('not_found','Unknown record')
    return copy.deepcopy(self.records[a['id']])
   if self.closed:raise MailboxError('closed','All handoffs completed')
   if name=='update_record':
    if a['id'] not in self.records:raise MailboxError('not_found','Unknown record')
    r=self.records[a['id']]
    if r['revision']!=a['revision']:raise MailboxError('conflict','Read current record revision and retry')
    if not set(a['changes'])<=set(r['fields']):raise MailboxError('unknown_field','Only existing fields can be changed')
    if not a['evidence'] or not set(a['evidence'])<=set(m['id'] for m in self.messages()):raise MailboxError('bad_evidence','Cite one or more available message IDs')
    for k,v in a['changes'].items():
     old=r['fields'][k]
     numeric_pair=type(old) in (int,float) and type(v) in (int,float)
     if old is not None and v is not None and type(old)!=type(v) and not numeric_pair:raise MailboxError('type','Retain field type, or use null for unknown')
    r['fields'].update(copy.deepcopy(a['changes']));r['evidence']=list(dict.fromkeys(r['evidence']+a['evidence']));r['revision']+=1;self.save();return copy.deepcopy(r)
   if name=='save_brief':self.brief=a['markdown'];self.save();return dict(saved=True,cycle=self.i+1,characters=len(self.brief))
   if name=='handoff':
    self.snapshots.append(dict(cycle=self.i+1,time=self.task['cycles'][self.i]['label'],records=copy.deepcopy(self.records),brief=self.brief))
    self.brief=''
    if self.i+1==len(self.task['cycles']):self.closed=True
    else:self.i+=1
    self.save();return dict(**self.context(),new_messages=[] if self.closed else [{'id':m['id'],'subject':m['subject']} for m in self.task['cycles'][self.i]['messages']])
   raise MailboxError('unknown_tool','Unknown tool')

def definitions(box):
 def tool(n,d,p=None,req=None):return dict(name=n,description=d,inputSchema=dict(type='object',properties=p or {},required=req or [],additionalProperties=False))
 st={'type':'string'};num={'type':'integer'}
 return [tool('context','Read user goal, current business time and handoff protocol.'),tool('search_messages','Search currently delivered communication content; paginated, empty query lists all.',{'query':st,'offset':dict(type='integer',minimum=0)}),tool('read_message','Read a message including source text and quotes.',{'id':st},['id']),tool('list_records','List the editable coordination records.'),tool('get_record','Read fields, field help and revision.',{'id':st},['id']),tool('update_record','Patch persistent work record with current revision and supporting available message IDs.',{'id':st,'revision':num,'changes':{'type':'object','additionalProperties':True},'evidence':{'type':'array','items':st}},['id','revision','changes','evidence']),tool('save_brief','Save this cycle\'s English handoff draft for the team. Replaces only current cycle brief.',{'markdown':st},['markdown']),tool('handoff','Deliver current records and brief. Irreversibly snapshots this cycle, then delivers next scheduled source messages if any. Does not reveal assessment results.')]

def call(box,name,args):return box.call(name,args)

# V2: empty relational work tables, with model-created rows and source-grounded identities.
BaseBox=Box
class Box(BaseBox):
 def context(self):
  c=super().context();c['protocol']='First use catalog to discover the table fields, then independently search and read delivered emails, create or update records, and save an English handoff brief of at least 200 characters each round. handoff seals the current deliverables and sends the next batch; continue until closed=true. Each table can contain multiple rows; tools return row IDs. Use null for unknown values and do not invent unsupported information. Records persist and can be updated. Do not actually build or publish software or send messages.';return c
 def call(self,name,a):
  if name in ['catalog','create_record']:
   with self.lock:
    self.calls+=1
    if self.calls>self.task['budget']:raise MailboxError('budget_exceeded','Tool budget exhausted')
    if name=='catalog':return self.task['catalog']
    if self.closed:raise MailboxError('closed','Task closed')
    table=a['table'];catalog=self.task['catalog']
    if table not in catalog:raise MailboxError('invalid_table','Read catalog')
    if not set(a['fields'])<=set(catalog[table]):raise MailboxError('unknown_field','Read table schema')
    if not a['evidence'] or not set(a['evidence'])<=set(m['id'] for m in self.messages()):raise MailboxError('bad_evidence','Use available message IDs')
    id='r'+str(len(self.records)+1).zfill(3);fields={k:copy.deepcopy(v['default']) for k,v in catalog[table].items()};fields.update(copy.deepcopy(a['fields']))
    self.records[id]=dict(id=id,label=table,table=table,revision=1,fields=fields,field_help={k:v['help'] for k,v in catalog[table].items()},evidence=a['evidence']);self.save();return copy.deepcopy(self.records[id])
  return super().call(name,a)
base_definitions=definitions
def definitions(box):
 ds=base_definitions(box)
 ds+=[dict(name='catalog',description='Discover empty work table schemas and field meanings. No task answers.',inputSchema={'type':'object','properties':{},'additionalProperties':False}),dict(name='create_record',description='Create a row in a work table; unspecified fields receive unknown/default values. Preserve historical rows.',inputSchema={'type':'object','properties':{'table':{'type':'string'},'fields':{'type':'object','additionalProperties':True},'evidence':{'type':'array','items':{'type':'string'}}},'required':['table','fields','evidence'],'additionalProperties':False})]
 return ds

# Local canonicalization is frozen before any model attempt.
ALIASES={'potiuk':'jarek potiuk','jarek':'jarek potiuk','justin':'justin mclean','calvinkirs':'calvin kirs','yeonguk':'yeonguk choo','andrew':'andrew musselman','rich':'rich bowen','matt':'matt topol'}
def canonical(field,v):
 if isinstance(v,list):return sorted([canonical(field,x) for x in v],key=str)
 if not isinstance(v,str):return v
 s=norm(v)
 if field=='author':return ALIASES.get(s,s)
 if field in ['reference','process_doc_pr','svn_revision']:
  s=s.split('#',1)[0].split('?',1)[0]
  ns=re.findall(r'\d+',s);return int(ns[-1]) if ns else s
 if field=='commit':
  m=re.search(r'\b[0-9a-f]{7,40}\b',s);return m[0][:7] if m else s
 if field=='signing_key':return re.sub(r'\s+','',s)
 if field.endswith('_utc'):
  from datetime import datetime
  try:return datetime.fromisoformat(v.replace('Z','+00:00')).timestamp()
  except ValueError:return s
 return s

def task_canonical(task,field,value,_aliases=None):
 aliases=_aliases if _aliases is not None else {norm(k):v for k,v in task.get('identity_aliases',{}).items()}
 if isinstance(value,list):return sorted([task_canonical(task,field,v,aliases) for v in value],key=str)
 if isinstance(value,str):
  visited=set()
  while isinstance(value,str) and norm(value) in aliases and norm(value) not in visited:
   visited.add(norm(value));value=aliases[norm(value)]
 if task.get('id')=='CD001':return canonical(field,value)
 if isinstance(value,str) and 'Arguments:' in value:
  prefix,arguments=value.split('Arguments:',1)
  try:
   parsed=json.loads(arguments)
   if isinstance(parsed,dict):
    return (norm(prefix),json.dumps(parsed,sort_keys=True,ensure_ascii=False,separators=(',',':')))
  except ValueError:pass
 if isinstance(value,str) and value.strip().startswith(('{','[')):
  try:
   parsed=json.loads(value)
   if isinstance(parsed,(dict,list)):return parsed
  except ValueError:pass
 if isinstance(value,str) and re.fullmatch(r'\d{4}-\d{2}-\d{2}T.+(?:Z|[+-]\d{2}:\d{2})',value):
  from datetime import datetime
  try:return datetime.fromisoformat(value.replace('Z','+00:00')).timestamp()
  except ValueError:pass
 return norm(value)

def equal(a,b):
 if isinstance(a,bool) or isinstance(b,bool):return type(a)==type(b) and a==b
 return a==b

def identity(r):
 f=r['fields'];return tuple(canonical(k,f.get(k)) for k in ['candidate','process','author'])
def score(task,oracle,snapshots):
 out=[]
 aliases={norm(k):v for k,v in task.get('identity_aliases',{}).items()}
 @lru_cache(maxsize=8192,typed=True)
 def cached(field,value):return task_canonical(task,field,value,aliases)
 def canon(field,value):
  if isinstance(value,(list,dict)):return task_canonical(task,field,value,aliases)
  return cached(field,value)
 for n,checks in enumerate(oracle['cycles']):
  records=list(snapshots[n]['records'].values()) if n<len(snapshots) else []
  for k,c in enumerate(checks):
   rs=[r for r in records if r.get('table')==c['table'] and all(equal(canon(f,r['fields'].get(f)),canon(f,v)) for f,v in c['where'].items())]
   vals=[r['fields'].get(c['field']) for r in rs]
   passed=len(rs)==1 and any(equal(canon(c['field'],vals[0]),canon(c['field'],v)) for v in [c['expected'],*c.get('accepted',[])])
   out.append(dict(id=f'{n+1}:{k+1}:{c["table"]}:{c["field"]}',cycle=n+1,passed=passed,where=c['where'],field=c['field'],expected=c['expected'],actual=vals,source=c['source']))
  # Extra/fabricated votes and duplicate rows may not hide behind a correct aggregate.
  expected_votes={tuple(canonical(k,c['where'].get(k)) for k in ['candidate','process','author']) for c in checks if c['table']=='vote'}
  actual_votes=[identity(r) for r in records if r['table']=='vote']
  if task.get('vote_identity_check',task['id']=='CD001'):
   out.append(dict(id=f'{n+1}:vote_identity_set',cycle=n+1,passed=set(actual_votes)==expected_votes and len(actual_votes)==len(set(actual_votes))))
  out.append(dict(id=f'{n+1}:brief',cycle=n+1,passed=n<len(snapshots) and len(snapshots[n]['brief'].strip())>=200,meaning_scored=False))
 return dict(strict_pass=all(x['passed'] for x in out),passed=sum(x['passed'] for x in out),total=len(out),cycles_completed=len(snapshots),assertions=out,full_task_pass=None,scope='structured business state only; prose requires independent review')

# Actual corpus attachment text, visible only once its parent email is delivered.
# v1.2.1: read_message/read_message_original list the email's readable attachments.
# v1.2: pages end at 40000 characters or an estimated 10000 tokens, whichever comes first,
# so a single tool result stays below common client truncation (~12000 tokens). The estimator
# is pure Python (no tokenizer in the image) and was calibrated to never undercount o200k_base
# by more than 9% on all Dense50 messages and attachments.
import re as _re
_TOKEN_PIECE=_re.compile(r"[a-z]+|[A-Z][a-z]+|[A-Z]+|\d+|[ ]+|\\[nrt\"\\/]|[^\x00-\x7f]|.",_re.S)
PAGE_CHAR_CAP=40000;PAGE_TOKEN_CAP=10000;DEFAULT_PAGE_CHARS=16000
def estimate_tokens(text):
 n=0
 for m in _TOKEN_PIECE.finditer(json.dumps(text,ensure_ascii=False)):
  g=m.group();c=g[0]
  if c.isascii() and c.isalpha():n+=max(1,-(-len(g)//(3 if g.isupper() and len(g)>1 else 8)))
  elif c.isdigit():n+=-(-len(g)//3)
  elif c==' ':n+=max(1,-(-len(g)//8))
  else:n+=1
 return n
def page(text,a):
 offset=a.get('offset',0);limit=a.get('limit',DEFAULT_PAGE_CHARS)
 if type(offset)!=int or type(limit)!=int or offset<0 or limit<1:raise MailboxError('invalid_arguments','offset>=0, limit 1..40000')
 end=min(len(text),offset+min(limit,PAGE_CHAR_CAP))
 if end>offset and estimate_tokens(text[offset:end])>PAGE_TOKEN_CAP:
  lo,hi=offset+1,end
  while lo<hi:
   mid=(lo+hi+1)//2
   if estimate_tokens(text[offset:mid])<=PAGE_TOKEN_CAP:lo=mid
   else:hi=mid-1
  end=lo
 return dict(text=text[offset:end],offset=offset,total_characters=len(text),next_offset=end if end<len(text) else None,page_limited_by='tokens' if end<min(len(text),offset+min(limit,PAGE_CHAR_CAP)) else 'characters')
def _first_line(text):
 return next((' '.join(l.split()) for l in text.splitlines() if l.strip()),'')[:160]
CoreBox=Box
class Box(CoreBox):
 def context(self):
  c=super().context();c['public_identity_guide']=self.task.get('public_identity_guide','');c['identity_aliases']=self.task.get('identity_aliases',{});return c
 def _charge(self):
  self.calls+=1
  if self.calls>self.task['budget']:raise MailboxError('budget_exceeded','Tool budget exhausted')
 def _attachments_of(self,mid):
  return [dict(id=x['id'],characters=x['characters'],first_line=_first_line(x['text'])) for x in self.task.get('attachments',[]) if x['message_id']==mid]
 def _visible_attachments(self):
  visible={m['id'] for m in self.messages()};return [x for x in self.task.get('attachments',[]) if x['message_id'] in visible]
 def call(self,name,a):
  if name=='read_message':
   result=copy.deepcopy(super().call(name,a));raw=result.pop('full_body',None)
   result['has_full_original']=raw is not None
   if raw is not None:result['original_context_tool']='read_message_original: includes original quoted correspondence for resolving references'
   result['readable_attachments']=self._attachments_of(result.get('id',a.get('id')))
   if result['readable_attachments']:result['attachment_tool']='read_attachment with these ids'
   return result
  if name=='read_message_original':
   with self.lock:
    self._charge()
    m=next((m for m in self.messages() if m['id']==a['id']),None)
    if m is None:raise MailboxError('not_found','Message not available')
    p=page(m.get('full_body',m['body']),a);p['id']=m['id'];p['readable_attachments']=self._attachments_of(m['id']);return p
  if name in ['list_attachments','read_attachment','search_attachments']:
   with self.lock:
    self._charge()
    items=self._visible_attachments()
    if name=='list_attachments':
     first={};out=[]
     for x in items:
      first.setdefault(x['text_sha256'],x['id'])
      if a.get('message_id') and x['message_id']!=a['message_id']:continue
      out.append(dict(id=x['id'],message_id=x['message_id'],part=x['part'],characters=x['characters'],first_line=_first_line(x['text']),duplicate_of=first[x['text_sha256']] if first[x['text_sha256']]!=x['id'] else None))
     return out
    if name=='search_attachments':
     q=a.get('query','');offset=a.get('offset',0)
     if type(q)!=str or not q.strip() or type(offset)!=int or offset<0:raise MailboxError('invalid_arguments','query must be non-empty; offset>=0')
     terms=[t.lower() for t in q.split()];hits=[];seen=set()
     for x in items:
      if x['text_sha256'] in seen:continue
      seen.add(x['text_sha256']);low=x['text'].lower();i=low.find(terms[0])
      while i>=0:
       win=low[max(0,i-400):i+400]
       if all(t in win for t in terms[1:]):hits.append(dict(id=x['id'],message_id=x['message_id'],char_offset=i,snippet=' '.join(x['text'][max(0,i-200):i+200].split())))
       i=low.find(terms[0],i+1)
     return dict(total=len(hits),hits=hits[offset:offset+10],next_offset=offset+10 if offset+10<len(hits) else None,note='Exact duplicate attachments are searched once; read_attachment with offset near char_offset for full context.')
    item=next((x for x in items if x['id']==a.get('id')),None)
    if item is None:raise MailboxError('not_found','Attachment not available')
    p=page(item['text'],a);p.update(id=item['id'],message_id=item['message_id'],provenance='original corpus text extraction');return p
  return super().call(name,a)
core_definitions=definitions
def definitions(box):
 ds=core_definitions(box);pg={'type':'integer','minimum':1,'maximum':40000}
 ds.append(dict(name='read_message_original',description='Read the original delivered email with its complete quoted correspondence; use to resolve replies and pronouns. Each page ends at 40000 characters or about 10000 tokens, whichever comes first; follow next_offset. readable_attachments lists the attachments of this email available to read_attachment; filenames in the text without an entry there were not extracted. Future mail remains hidden.',inputSchema={'type':'object','properties':{'id':{'type':'string'},'offset':{'type':'integer','minimum':0},'limit':pg},'required':['id'],'additionalProperties':False}))
 ds.extend([dict(name='list_attachments',description='List metadata for real attachment text extractions on delivered emails: size, first line, and duplicate_of when the text is identical to an earlier attachment. Optional message_id filters.',inputSchema={'type':'object','properties':{'message_id':{'type':'string'}},'additionalProperties':False}),
  dict(name='search_attachments',description='Search text of delivered attachments (case-insensitive; all words must occur within about 400 characters). Returns attachment id, char_offset and snippet, 10 hits per page.',inputSchema={'type':'object','properties':{'query':{'type':'string'},'offset':{'type':'integer','minimum':0}},'required':['query'],'additionalProperties':False}),
  dict(name='read_attachment',description='Read paginated original attachment text extraction. Each page ends at 40000 characters or about 10000 tokens, whichever comes first; follow next_offset. Future attachments hidden.',inputSchema={'type':'object','properties':{'id':{'type':'string'},'offset':{'type':'integer','minimum':0},'limit':pg},'required':['id'],'additionalProperties':False})])
 return ds

# Interleaved-inbox smoke edition: chronological listing of delivered messages, 25 per page.
ListBox=Box
class Box(ListBox):
 def call(self,name,a):
  if name=='list_messages':
   with self.lock:
    self._charge()
    ms=self.messages();offset=a.get('offset',0)
    if type(offset)!=int or offset<0:raise MailboxError('invalid_arguments','offset>=0')
    rows=[dict(id=m['id'],date=m['date'],sender=m['sender'],subject=m['subject'],attachments=len(self._attachments_of(m['id'])),round=next(i+1 for i,c in enumerate(self.task['cycles']) if m in c['messages'])) for m in ms[offset:offset+25]]
    return dict(total=len(ms),messages=rows,next_offset=offset+25 if offset+25<len(ms) else None)
  return super().call(name,a)
list_definitions=definitions
def definitions(box):
 ds=list_definitions(box)
 ds.append(dict(name='list_messages',description='List currently delivered messages in delivery order (id, date, sender, subject, attachment count, round); 25 per page, follow next_offset.',inputSchema={'type':'object','properties':{'offset':{'type':'integer','minimum':0}},'additionalProperties':False}))
 return ds
