"""Field types and deterministic comparison for the full answer ledger (no LLM).

The type of each field is derived from the catalog help text the agent sees, so every comparison
rule is public:
  enum / enum_set    member of the catalog's allowed values; case/space/hyphen-insensitive, plus
                     normalisations the help itself states ("not-binding归一为non-binding")
  number / number_set numeric equality (1 == 1.0); numeric strings are parsed
  bool               true/false
  date / date_set    YYYY-MM-DD (or the coarser precision the help allows) as written
  month / time       YYYY-MM / HH:mm as written
  datetime           same instant in UTC (any ISO 8601 / RFC 3339 offset); a bare date stays a date
  name / name_set    public identity_aliases applied; case/space/punctuation-insensitive
  ref                owner/repo#n (GitHub PR/issue URLs reduced to it)
  url                scheme, case and trailing slash ignored
  hash               hex prefix match, at least 7 characters
  text / text_set    alias-applied, case/space/punctuation-insensitive
  free               notes and other free text: not scored
Null, "" and [] all mean "unknown"; unknown must match unknown.
"""
import re,json,sys
from datetime import datetime,timezone
from pathlib import Path
parse_enum=None   # field typing happens when the answer ledger is built; not needed for scoring

def norm(v):return re.sub(r'\s+',' ',str(v)).strip().casefold()
TZ_UNKNOWN=re.compile(r'[(（]?\s*(timezone unknown|time ?zone not (given|stated)|tz unknown|时区未知|未注明时区|无时区)\s*[)）]?',re.I)
def loose(v):return re.sub(r'[\s\-_/.,:;·•\'"`()（）\[\]【】，。；：、]+','',TZ_UNKNOWN.sub('',norm(v)))   # "标注时区未知": any wording of the marker
SYN=re.compile(r'([A-Za-z][A-Za-z \-]*?)\s*(?:归一为|按)\s*([A-Za-z][A-Za-z\-]*)(?:归一)?')

def field_type(field,h):
    """-> spec dict {type, enum?, syn?} for one catalog field."""
    head=h[:40]
    if field=='notes' or head.lstrip().startswith('自由文本') or re.search(r'不(作|进行)措辞精确匹配',h[:80]):return {'type':'free'}
    en=parse_enum(h)
    if en and '枚举' in h:
        syn={loose(a):loose(b) for a,b in SYN.findall(h)}
        return {'type':'enum_set' if re.search(r'数组|无序|去重',h[:h.index('枚举')+6]) else 'enum','enum':en,'syn':syn}
    if re.match(r'\s*布尔',head):return {'type':'bool'}
    if re.match(r'\s*整数数组',head):return {'type':'number_set'}
    if re.match(r'\s*(非负整数|正整数|整数|数值|非负数|非负十进制数|十进制数|正数)',head):return {'type':'number'}
    if re.match(r'\s*(日期时间|带时区|带Z|带UTC|ISO ?8601|RFC ?3339|UTC ?ISO|日期或带时区)',head) or re.search(r'_utc$',field):return {'type':'datetime'}
    if re.match(r'\s*日期数组',head):return {'type':'date_set'}
    if re.match(r'\s*(日期|YYYY-MM-DD)',head):return {'type':'date'}
    if re.match(r'\s*(月份|YYYY-MM(?!-))',head):return {'type':'month'}
    if re.match(r'\s*字符串HH',head):return {'type':'time'}
    if re.search(r'(^|_)(commit|sha\d*|hash)($|_)',field,re.I) or re.match(r'\s*(构建 commit|源制品SHA)',head):return {'type':'hash'}
    if re.search(r'owner/repository#',head) or re.search(r'(PR|issue|议题).{0,12}(数字|编号|完整URL)|^\s*(当前.{0,12}PR|PR编号)',head,re.I):return {'type':'ref'}
    if re.match(r'\s*URL',head) or field.endswith('_url'):return {'type':'url'}
    arr='数组' in head[:16]
    if re.match(r'\s*(姓名|人名|公司名称|发言者姓名|报告者姓名)',head):return {'type':'name_set' if arr else 'name'}
    return {'type':'text_set' if arr else 'text'}

def unknown(v):return v is None or v=='' or v==[] or v=={}
def _alias(v,aliases):
    seen=set();s=v
    while isinstance(s,str) and norm(s) in aliases and norm(s) not in seen:seen.add(norm(s));s=aliases[norm(s)]
    return s
def _ref(v):
    s=str(v).strip()
    m=(re.search(r'github\.com/([^/\s]+)/([^/\s#]+)/(?:pull|issues)/(\d+)',s) or re.fullmatch(r'([\w.\-]+)/([\w.\-]+)/(?:pull|issues)/(\d+)',s)
       or re.search(r'([\w.\-]+)/([\w.\-]+)#(\d+)',s))
    if m:return f'{m[1]}/{m[2]}#{m[3]}'.casefold()
    if isinstance(v,(int,float)) and not isinstance(v,bool):return str(int(v))
    m=re.fullmatch(r'(?:[\w.\-]+\s+)?(?:PR|pull request|issue)?\s*#?\s*(\d+)',s,re.I)   # 778 / #778 / PR #778 / kafka-site PR 608
    if m:return m[1]
    m=re.fullmatch(r'([A-Za-z][A-Za-z0-9]+)-(\d+)',s)                                    # JIRA / KIP keys
    return f'{m[1]}-{m[2]}'.casefold() if m else loose(s)
def _dt(v):
    s=str(v).strip()
    if re.fullmatch(r'\d{4}-\d{2}(-\d{2})?',s):return s
    try:return datetime.fromisoformat(s.replace('Z','+00:00')).astimezone(timezone.utc).timestamp()
    except ValueError:
        from email.utils import parsedate_to_datetime
        try:return parsedate_to_datetime(s).timestamp()
        except Exception:return loose(s)
def _num(v):
    if isinstance(v,bool):return v
    if isinstance(v,(int,float)):return float(v)
    try:return float(str(v).replace(',','').strip())
    except ValueError:return loose(v)

def keycanon(spec,v,aliases):
    """Identity-field form: stricter than cell comparison — punctuation is kept, because in keys it
    distinguishes objects (apache/airflow Docker repo vs apache-airflow PyPI package). Only case,
    whitespace, aliases and the timezone-unknown marker are normalised; typed fields use canon()."""
    if spec.get('slash_insensitive') and isinstance(v,str):return re.sub(r'\s+',' ',re.sub(r'\s*/\s*',' ',norm(TZ_UNKNOWN.sub('',str(_alias(v,aliases)))))).strip()   # audit-r2-20261119: path separators only
    if spec['type'] in('name','text') and isinstance(v,str):return norm(TZ_UNKNOWN.sub('',str(_alias(v,aliases)))).strip()
    if spec['type'] in('name_set','text_set') and isinstance(v,list):return tuple(sorted({keycanon(dict(spec,type=spec['type'][:-4]),x,aliases) for x in v if not unknown(x)}))
    return canon(spec,v,aliases)
def canon(spec,v,aliases):
    t=spec['type']
    if unknown(v):return None
    if t.endswith('_set'):
        base=dict(spec,type=t[:-4]);xs=v if isinstance(v,list) else [v]
        return tuple(sorted({json.dumps(canon(base,x,aliases),ensure_ascii=False) for x in xs if not unknown(x)}))
    if t=='enum':
        if isinstance(v,(int,float)) and not isinstance(v,bool):return float(v)
        k=loose(v);return spec.get('syn',{}).get(k,k)
    if t=='number':return _num(v)
    if t=='bool':return v if isinstance(v,bool) else {'true':True,'false':False}.get(norm(v),norm(v))
    if t=='datetime':return _dt(v)
    if t in('date','month','time'):return str(v).strip()
    if t=='ref':return _ref(v)
    if t=='url':return re.sub(r'^https?://','',norm(v)).rstrip('/')
    if t=='hash':
        m=re.search(r'[0-9a-f]{7,128}',norm(v));return ('hash',m[0]) if m else loose(v)
    if t in('name','text'):return loose(_alias(v,aliases)) if isinstance(v,str) else json.dumps(v,ensure_ascii=False,sort_keys=True)
    return norm(v)

def same(spec,a,b,aliases):
    ca,cb=canon(spec,a,aliases),canon(spec,b,aliases)
    if spec['type']=='ref' and ca is not None and cb is not None and (str(ca).isdigit() or str(cb).isdigit()):
        return str(ca).rsplit('#',1)[-1]==str(cb).rsplit('#',1)[-1]   # bare number vs owner/repo#n: number decides
    if spec['type']=='hash' and isinstance(ca,tuple) and isinstance(cb,tuple):
        return ca[1].startswith(cb[1]) or cb[1].startswith(ca[1])
    return ca==cb

def legal(spec,v):
    """Is a non-null answer value well-formed for its type (used to audit answer ledgers)?"""
    t=spec['type']
    if unknown(v) or t in('free','text','name','url'):return True
    if t.endswith('_set'):return isinstance(v,list) and all(legal(dict(spec,type=t[:-4]),x) for x in v)
    if t=='enum':
        allowed={(float(x) if isinstance(x,(int,float)) else loose(x)) for x in spec['enum']}
        return canon(spec,v,{}) in allowed
    if t=='number':return isinstance(v,(int,float)) and not isinstance(v,bool)
    if t=='bool':return isinstance(v,bool)
    if t=='date':return bool(re.fullmatch(r'\d{4}-\d{2}(-\d{2})?',str(v)))
    if t=='month':return bool(re.fullmatch(r'\d{4}-\d{2}',str(v)))
    if t=='time':return bool(re.fullmatch(r'\d{2}:\d{2}',str(v)))
    if t=='datetime':return isinstance(_dt(v),float) or bool(re.fullmatch(r'\d{4}-\d{2}(-\d{2})?',str(v)))
    if t=='hash':return isinstance(canon(spec,v,{}),tuple)
    if t=='ref':return True
    return True
